"""
Single-instance enforcement (Windows).

Birinci instance bir named mutex sahiplenir + bir named manual-reset event
yaratir. Ikinci instance baslatildiginda mutex sahipligini alamayacagi icin
"zaten calisiyor" anlar; event'e SetEvent atip cikar. Birinci instance'in
arka planinda WaitForSingleObject ile bekleyen thread olay tetiklenince
on_show callback'ini cagirir (GUI'yi tray'den geri getirmek icin kullanilir).

Mutex/event isimleri "Local\\" namespace'inde — yalnizca ayni Windows oturumu
icinde benzersiz. Bu istedigimiz davranis (her kullanicinin kendi instance'i).

Surec dustugunde Windows handle'lari otomatik kapatir → mutex serbest kalir,
yani crash sonrasi sonsuz kilitlenme yok.
"""

from __future__ import annotations

import ctypes
import logging
import threading
from ctypes import wintypes
from typing import Callable, Optional


MUTEX_NAME = "Local\\ClaudeSchedulerSingleInstance"
EVENT_NAME = "Local\\ClaudeSchedulerShowWindow"

# Win32 constants
ERROR_ALREADY_EXISTS = 183
EVENT_MODIFY_STATE = 0x0002
SYNCHRONIZE = 0x00100000
INFINITE = 0xFFFFFFFF
WAIT_OBJECT_0 = 0


def _setup_kernel32():
    k = ctypes.windll.kernel32
    k.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CreateEventW.argtypes = [
        wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR,
    ]
    k.CreateEventW.restype = wintypes.HANDLE
    k.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    k.OpenEventW.restype = wintypes.HANDLE
    k.SetEvent.argtypes = [wintypes.HANDLE]
    k.SetEvent.restype = wintypes.BOOL
    k.ResetEvent.argtypes = [wintypes.HANDLE]
    k.ResetEvent.restype = wintypes.BOOL
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.CloseHandle.restype = wintypes.BOOL
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.WaitForSingleObject.restype = wintypes.DWORD
    k.GetLastError.restype = wintypes.DWORD
    return k


_kernel32 = _setup_kernel32()


class SingleInstance:
    """Süreç ömrü boyunca yaşamalı (release() çağrılana kadar handle'ları tut)."""

    def __init__(self):
        self.mutex_handle: Optional[int] = None
        self.event_handle: Optional[int] = None
        self.is_first_instance: bool = False
        self._listening = False

    def acquire(self) -> bool:
        """True dönerse: birinci instance'iz, devam.
        False dönerse: zaten çalışan bir instance var."""
        self.mutex_handle = _kernel32.CreateMutexW(None, False, MUTEX_NAME)
        last_error = _kernel32.GetLastError()

        if not self.mutex_handle:
            logging.warning("CreateMutexW failed (err=%d) — singleton disabled, "
                            "running without enforcement.", last_error)
            self.is_first_instance = True
            return True

        if last_error == ERROR_ALREADY_EXISTS:
            # Mevcut bir instance var; mutex referansımızı bırak
            _kernel32.CloseHandle(self.mutex_handle)
            self.mutex_handle = None
            self.is_first_instance = False
            return False

        # First instance — show-window event'ini de yarat (manual-reset, initial unsignaled)
        self.event_handle = _kernel32.CreateEventW(None, True, False, EVENT_NAME)
        if not self.event_handle:
            logging.warning("CreateEventW failed (err=%d) — show-window IPC won't work.",
                            _kernel32.GetLastError())
        self.is_first_instance = True
        return True

    def release(self):
        if self.event_handle:
            _kernel32.CloseHandle(self.event_handle)
            self.event_handle = None
        if self.mutex_handle:
            _kernel32.CloseHandle(self.mutex_handle)
            self.mutex_handle = None

    @staticmethod
    def signal_show_window() -> bool:
        """İkinci instance tarafından çağrılır: birinci instance'a 'show window' sinyali gönder."""
        handle = _kernel32.OpenEventW(EVENT_MODIFY_STATE, False, EVENT_NAME)
        if not handle:
            return False
        ok = bool(_kernel32.SetEvent(handle))
        _kernel32.CloseHandle(handle)
        return ok

    def listen_show_requests(self, on_show: Callable[[], None]):
        """Arka plan thread'inde event'i dinler; tetiklendiğinde on_show çağrılır."""
        if self._listening or not self.event_handle:
            return
        self._listening = True

        event_handle = self.event_handle  # capture

        def wait_loop():
            while True:
                if not self.event_handle:
                    break
                result = _kernel32.WaitForSingleObject(event_handle, INFINITE)
                if result == WAIT_OBJECT_0:
                    _kernel32.ResetEvent(event_handle)
                    try:
                        on_show()
                    except Exception:
                        logging.exception("on_show callback failed")
                else:
                    # Wait failed; bail out to avoid busy loop
                    break

        threading.Thread(target=wait_loop, daemon=True,
                         name="SingleInstance-Listener").start()
