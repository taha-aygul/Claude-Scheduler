"""
Claude Scheduler - UI Automation (optional, opt-in per task)
============================================================
pyautogui + pygetwindow + pyperclip kullanarak Claude Desktop uygulamasina
otomatik mesaj gonderir. Bu Yontem CLI'nin Claude Desktop'in 5-saatlik
session penceresine deymediginde fallback olarak kullanilir.

Kullanim notlari:
- Claude Desktop calisir durumda olmalidir (kapali ise hata doner).
- Cihaz acik ve oturum acilmis olmalidir; ekran kilitliyken calismaz.
- Pencere onceden focus'tayken bizi bozmamak adina onceki active window
  restore edilmeye calisilir.
- Failsafe: pyautogui FAILSAFE=True; mouse'u sol-ust koseye itelersen abort.
"""

from __future__ import annotations

import logging
import time
import subprocess
from typing import Optional


def is_available() -> bool:
    """Tum bagimliliklar import edilebilir mi?"""
    try:
        import pyautogui  # noqa: F401
        import pygetwindow  # noqa: F401
        import pyperclip  # noqa: F401
        return True
    except ImportError:
        return False


def is_claude_desktop_running() -> bool:
    """tasklist'ten Claude.exe arar. Windows'ta case-insensitive."""
    try:
        CREATE_NO_WINDOW = 0x08000000
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Claude.exe", "/NH"],
            capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            creationflags=CREATE_NO_WINDOW,
        )
        return "claude.exe" in (r.stdout or "").lower()
    except Exception:
        # Fallback: find_claude_window var mı bak
        try:
            return find_claude_window() is not None
        except Exception:
            return False


def find_claude_window():
    """Claude Desktop'in ana penceresini bul. Bulamazsa None."""
    try:
        import pygetwindow as gw
    except ImportError:
        return None
    try:
        candidates = gw.getAllWindows()
    except Exception:
        return None
    for w in candidates:
        title = (w.title or "").strip()
        if not title:
            continue
        # 'Claude' geçen ama kendi schedulerimiz/Code CLI olmayan
        low = title.lower()
        if "claude" not in low:
            continue
        if "scheduler" in low:
            continue
        if "code" in low and "vs" in low:  # VS Code 'Claude Code' eklentisi vb.
            continue
        # Görünür ve makul boyutta olmalı
        try:
            if w.width < 200 or w.height < 200:
                continue
        except Exception:
            pass
        return w
    return None


def send_message_to_desktop(message: str, new_chat: bool = True,
                             type_delay: float = 0.05) -> dict:
    """Claude Desktop'a otomatik mesaj gönderir.

    returns: {"ok": bool, "error": str|None}
    """
    if not is_available():
        return {"ok": False, "error": "pyautogui/pygetwindow/pyperclip not installed"}

    if not is_claude_desktop_running():
        return {
            "ok": False,
            "error": "Claude Desktop is not running. Open it first, then retry.",
        }

    import pyautogui
    import pygetwindow as gw
    import pyperclip

    pyautogui.FAILSAFE = True  # mouse to (0,0) abort

    # Save current foreground window
    try:
        prev_win = gw.getActiveWindow()
    except Exception:
        prev_win = None

    win = find_claude_window()
    if win is None:
        return {
            "ok": False,
            "error": "Claude Desktop window not detected. Is the main window visible?",
        }

    try:
        # 1) Activate Claude window
        try:
            win.activate()
        except Exception:
            try:
                win.minimize()
                time.sleep(0.2)
                win.restore()
            except Exception:
                pass
        time.sleep(0.7)

        # 2) Optionally start a new chat
        if new_chat:
            pyautogui.hotkey("ctrl", "n")
            time.sleep(0.9)

        # 3) Re-find window (size/position may shift), click in lower portion to focus input
        win = find_claude_window() or win
        try:
            cx = win.left + max(80, win.width // 2)
            cy = win.top + win.height - 80
            pyautogui.click(cx, cy)
            time.sleep(0.3)
        except Exception:
            pass

        # 4) Use clipboard for reliable unicode input
        previous_clipboard = ""
        try:
            previous_clipboard = pyperclip.paste()
        except Exception:
            pass

        try:
            pyperclip.copy(message)
            time.sleep(0.15)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.4)
        finally:
            # Restore previous clipboard (avoid leaking message into user's clipboard history)
            try:
                # Schedule a delayed restore (after Enter is sent)
                pass
            except Exception:
                pass

        # 5) Send
        pyautogui.press("enter")
        time.sleep(0.6)

        # 6) Restore clipboard
        if previous_clipboard:
            try:
                pyperclip.copy(previous_clipboard)
            except Exception:
                pass

        return {"ok": True, "error": None}
    except Exception as e:
        logging.exception("UI automation failed: %s", e)
        return {"ok": False, "error": str(e)}
    finally:
        # Restore previous foreground window
        if prev_win is not None:
            try:
                prev_win.activate()
            except Exception:
                pass
