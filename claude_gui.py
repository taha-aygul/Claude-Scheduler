"""
Claude Scheduler - GUI v2 (single process: GUI + Tray)
======================================================
Tek surec mimarisi: tkinter ana thread'de calisir, pystray arka plan
thread'inde. X butonu pencereyi tray'e gizler; tray "Quit" tum process'i
kapatir. Logon trigger 'tray' komutuyla baslatir, window withdrawn olarak
sessizce yatar.

Dahili bilesenler:
  - JellyMascot: sidebar'da hep oynayan tatli mor maskot
  - SmartAuthBanner: 3 state (hidden/verifying/error) - varsayilan gizli
  - TasksPage / SettingsPage / LogsPage / AboutPage
  - TaskDialog: gorev ekle/duzenle modal'i
"""

import math
import os
import random
import sys
import threading
import subprocess
import webbrowser
import tkinter as tk
from tkinter import messagebox, filedialog
from pathlib import Path
from datetime import datetime, timedelta

import customtkinter as ctk

try:
    import pystray
    from PIL import Image
except ImportError:
    pystray = None
    Image = None

from i18n import t, set_lang, get_lang
from claude_scheduler import (
    APP_NAME, CONFIG_PATH, LOG_PATH, APPDATA, TASK_PREFIX, TRAY_TASK_NAME,
    DEFAULT_TASK,
    load_config, save_config, find_claude_command, run_claude_message,
    register_app_task, unregister_app_task, install_tray_logon, uninstall_tray_logon,
    is_scheduled_task_registered, task_scheduler_name, validate_time, new_task_id,
    cleanup_legacy_tasks, run_task_by_id, run_all_open_tasks,
    find_claude_account_info, is_tray_autostart_enabled, setup_logging,
    is_claude_recently_active, estimate_session_reset_seconds, find_missed_tasks,
)
import logging

try:
    import ui_automation as _uia
    _UIA_AVAILABLE = _uia.is_available()
except Exception:
    _uia = None
    _UIA_AVAILABLE = False

CREATE_NEW_CONSOLE = 0x00000010
CREATE_NO_WINDOW = 0x08000000

APP_VERSION = "0.1.4"

# ---- Renk paleti ------------------------------------------------------------
PURPLE = "#7C3AED"
PURPLE_HOVER = "#9F62FF"
PURPLE_LIGHT = "#A78BFA"
PURPLE_LIGHTER = "#C4B5FD"
INDIGO = "#4F46E5"
INDIGO_HOVER = "#6366F1"
SUCCESS = "#10B981"
WARNING = "#F59E0B"
DANGER = "#EF4444"
DANGER_HOVER = "#F87171"
SURFACE_DARK = "#1E1B2E"
SURFACE_DARKER = "#15131F"
SURFACE_LIGHT = "#2A2640"
TEXT_DIM = "#9CA3AF"


def asset_path(name: str) -> Path:
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "assets" / name
    return Path(__file__).parent / "assets" / name


_DAY_KEYS_SHORT = ["gui_day_mon", "gui_day_tue", "gui_day_wed",
                   "gui_day_thu", "gui_day_fri", "gui_day_sat", "gui_day_sun"]
_DAY_KEYS_FULL = ["gui_day_full_mon", "gui_day_full_tue", "gui_day_full_wed",
                  "gui_day_full_thu", "gui_day_full_fri", "gui_day_full_sat",
                  "gui_day_full_sun"]


def schedule_summary(task: dict) -> str:
    """Card altında gösterilecek tek satırlık schedule özeti."""
    schedule_type = task.get("schedule_type", "daily")
    time_str = task.get("time", "?")

    if schedule_type == "weekly":
        days = sorted(set(task.get("days_of_week", [])))
        if not days:
            return t("gui_summary_daily", time_str)
        if days == [0, 1, 2, 3, 4, 5, 6]:
            return t("gui_summary_weekly_all", time_str)
        if days == [0, 1, 2, 3, 4]:
            return t("gui_summary_weekly_weekdays", time_str)
        if days == [5, 6]:
            return t("gui_summary_weekly_weekend", time_str)
        labels = ", ".join(t(_DAY_KEYS_FULL[d]) for d in days)
        return t("gui_summary_weekly", labels, time_str)

    if schedule_type == "monthly":
        day = int(task.get("day_of_month", 1))
        return t("gui_summary_monthly", day, time_str)

    if schedule_type == "yearly":
        day = int(task.get("day_of_month", 1))
        month = int(task.get("month_of_year", 1))
        month_label = t(f"gui_month_{month}")
        return t("gui_summary_yearly", month_label, day, time_str)

    return t("gui_summary_daily", time_str)


# ---- Day-of-week button selector ------------------------------------------
class DayOfWeekSelector(ctk.CTkFrame):
    """7 yuvarlak buton: Pzt..Paz. Tıkla, seçimi toggle et."""

    def __init__(self, master, initial_days=None):
        super().__init__(master, fg_color="transparent")
        self.selected = set(initial_days if initial_days is not None
                            else [0, 1, 2, 3, 4, 5, 6])
        self.buttons = []
        for i in range(7):
            btn = ctk.CTkButton(
                self, text=t(_DAY_KEYS_SHORT[i]), width=42, height=42,
                corner_radius=21, font=("Segoe UI", 11, "bold"),
                command=lambda i=i: self._toggle(i),
            )
            btn.pack(side="left", padx=3)
            self.buttons.append(btn)
        self._refresh()

    def _toggle(self, day_idx):
        if day_idx in self.selected:
            self.selected.discard(day_idx)
        else:
            self.selected.add(day_idx)
        self._refresh()

    def _refresh(self):
        for i, btn in enumerate(self.buttons):
            if i in self.selected:
                btn.configure(
                    fg_color=PURPLE, hover_color=PURPLE_HOVER,
                    text_color="#FFFFFF",
                )
            else:
                btn.configure(
                    fg_color="#374151", hover_color="#4B5563",
                    text_color=TEXT_DIM,
                )

    def get_days(self):
        return sorted(self.selected)

    def set_days(self, days):
        self.selected = set(days)
        self._refresh()


# ---- Splash screen ----------------------------------------------------------
class Splash(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        self.overrideredirect(True)
        self.configure(fg_color=SURFACE_DARKER)
        w, h = 420, 220
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass

        ctk.CTkLabel(
            self, text=t("gui_app_title"),
            font=("Segoe UI", 28, "bold"),
            text_color=PURPLE,
        ).pack(pady=(40, 6))
        ctk.CTkLabel(
            self, text=t("gui_app_tagline"),
            font=("Segoe UI", 12),
            text_color=TEXT_DIM,
        ).pack()

        pb = ctk.CTkProgressBar(self, width=300, mode="indeterminate",
                                progress_color=PURPLE)
        pb.pack(pady=24)
        pb.start()

        ctk.CTkLabel(
            self, text=t("gui_splash_loading"),
            font=("Segoe UI", 10),
            text_color=TEXT_DIM,
        ).pack()


# ---- Usage Panel (sağ alt köşe mini widget) -------------------------------
class UsagePanel(ctk.CTkToplevel):
    """Sağ alt köşede yer alan, always-on-top, başlıksız mini panel.

    Bilgileri:
      - Claude session aktif mi (mtime heuristic)
      - Tahmini 5h reset (en son aktiviteye 5h ekle)
      - Son task run (zaman + outcome)
      - Sıradaki task (zaman + ad)

    NOT: Anthropic'in gerçek `5-hour limit %` rakamlarına dışarıdan API
    erişimimiz yok — bu panel kendi tespitlerimize dayanır, indikatif.
    """

    WIDTH = 300
    HEIGHT = 180

    def __init__(self, master):
        super().__init__(master)
        self.title(t("gui_usage_panel_title"))
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=SURFACE_DARK)

        self._position_bottom_right()
        self._build()

        # Drag support
        self._drag_offset = (0, 0)
        self.bind("<ButtonPress-1>", self._on_drag_start)
        self.bind("<B1-Motion>", self._on_drag_move)

        # Periodic refresh
        self._refresh()

    def _position_bottom_right(self):
        try:
            self.update_idletasks()
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            x = sw - self.WIDTH - 24
            y = sh - self.HEIGHT - 64  # taskbar üstü
            self.geometry(f"{self.WIDTH}x{self.HEIGHT}+{x}+{y}")
        except Exception:
            pass

    def _build(self):
        # Header row: title + close button
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(8, 4))
        ctk.CTkLabel(
            header, text=t("gui_usage_panel_title"),
            font=("Segoe UI", 11, "bold"), text_color=PURPLE, anchor="w",
        ).pack(side="left")
        ctk.CTkButton(
            header, text="✕", width=22, height=22, corner_radius=11,
            fg_color="transparent", hover_color="#374151",
            text_color=TEXT_DIM, font=("Segoe UI", 11),
            command=self._close,
        ).pack(side="right")

        # Active session indicator
        self.session_dot = ctk.CTkLabel(
            self, text="●", font=("Segoe UI", 14), width=18,
        )
        self.session_label = ctk.CTkLabel(
            self, text="...", font=("Segoe UI", 11), anchor="w",
        )
        # Use a row frame for dot + label
        row1 = ctk.CTkFrame(self, fg_color="transparent")
        row1.pack(fill="x", padx=12, pady=2)
        self.session_dot.pack(in_=row1, side="left", padx=(0, 6))
        self.session_label.pack(in_=row1, side="left", fill="x", expand=True)

        # Reset estimate
        self.reset_label = ctk.CTkLabel(
            self, text="", font=("Segoe UI", 10), text_color=TEXT_DIM,
            anchor="w",
        )
        self.reset_label.pack(fill="x", padx=12, pady=(0, 6))

        # Divider
        ctk.CTkFrame(self, fg_color="#2A2640", height=1).pack(fill="x", padx=12, pady=4)

        # Last run
        ctk.CTkLabel(
            self, text=t("gui_usage_last_run"),
            font=("Segoe UI", 9, "bold"), text_color=TEXT_DIM, anchor="w",
        ).pack(fill="x", padx=12)
        self.last_run_label = ctk.CTkLabel(
            self, text="—", font=("Segoe UI", 10), anchor="w",
        )
        self.last_run_label.pack(fill="x", padx=12, pady=(0, 4))

        # Next run
        ctk.CTkLabel(
            self, text=t("gui_usage_next_run"),
            font=("Segoe UI", 9, "bold"), text_color=TEXT_DIM, anchor="w",
        ).pack(fill="x", padx=12)
        self.next_run_label = ctk.CTkLabel(
            self, text="—", font=("Segoe UI", 10), anchor="w",
        )
        self.next_run_label.pack(fill="x", padx=12, pady=(0, 4))

    def _refresh(self):
        try:
            cfg = load_config()
            lookback = float(cfg.get("active_lookback_hours", 4))
            active, latest_mt = is_claude_recently_active(within_hours=lookback)

            if active:
                self.session_dot.configure(text_color=SUCCESS)
                self.session_label.configure(
                    text=t("gui_usage_session_active"),
                    text_color="#A7F3D0",
                )
                remaining = estimate_session_reset_seconds(latest_mt)
                if remaining is not None:
                    self.reset_label.configure(
                        text=t("gui_usage_reset_in", _format_duration(remaining)),
                    )
                else:
                    self.reset_label.configure(text="")
            else:
                self.session_dot.configure(text_color=TEXT_DIM)
                self.session_label.configure(
                    text=t("gui_usage_session_idle"),
                    text_color=TEXT_DIM,
                )
                self.reset_label.configure(
                    text=t("gui_usage_reset_idle"),
                )

            # Last run (across all tasks: en son last_run_at)
            tasks = cfg.get("tasks", [])
            last_run_pair = None  # (datetime, task)
            for t_ in tasks:
                lr = t_.get("last_run_at", "")
                if not lr:
                    continue
                try:
                    dt = datetime.fromisoformat(lr)
                    if last_run_pair is None or dt > last_run_pair[0]:
                        last_run_pair = (dt, t_)
                except ValueError:
                    continue
            if last_run_pair:
                dt, t_ = last_run_pair
                outcome = t_.get("last_run_outcome", "")
                outcome_dot = {
                    "ok": "✓",
                    "skipped_active": "○",
                    "not_logged_in": "⚠",
                    "error": "✗",
                }.get(outcome, "·")
                self.last_run_label.configure(
                    text=f"{outcome_dot} {t_.get('name','?')} — "
                         f"{dt.strftime('%H:%M')}",
                )
            else:
                self.last_run_label.configure(text="—")

            # Next run (en yakın enabled task'in saati — bugün geçmişse yarın varsayar)
            now = datetime.now()
            best = None  # (when_dt, task)
            for t_ in tasks:
                if not t_.get("enabled", True):
                    continue
                tstr = t_.get("time", "")
                if ":" not in tstr:
                    continue
                try:
                    hh, mm = map(int, tstr.split(":"))
                except ValueError:
                    continue
                today_at = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
                if today_at <= now:
                    today_at = today_at + timedelta(days=1)
                if best is None or today_at < best[0]:
                    best = (today_at, t_)
            if best:
                when_dt, t_ = best
                delta = when_dt - now
                secs = max(0, int(delta.total_seconds()))
                self.next_run_label.configure(
                    text=f"{t_.get('name','?')} — "
                         f"{when_dt.strftime('%H:%M')} (in {_format_duration(secs)})",
                )
            else:
                self.next_run_label.configure(text="—")
        except Exception:
            logging.exception("UsagePanel refresh failed")

        # Re-schedule in 30s
        try:
            self.after(30000, self._refresh)
        except Exception:
            pass

    def _on_drag_start(self, event):
        self._drag_offset = (event.x_root - self.winfo_x(),
                             event.y_root - self.winfo_y())

    def _on_drag_move(self, event):
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.geometry(f"+{x}+{y}")

    def _close(self):
        # Settings'i de güncelle ki bir daha açılışta gelmesin
        try:
            cfg = load_config()
            cfg["show_usage_panel"] = False
            save_config(cfg)
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass


def _format_duration(seconds: float) -> str:
    """Saniyeyi 'Xh Ym' / 'Ym' formatına çevirir."""
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m = rem // 60
    if h > 0:
        return f"{h}h {m}m"
    return f"{m}m"


# ---- Jelly Mascot -----------------------------------------------------------
class JellyMascot:
    """Sidebar'in tepesinde duran tatli, sarmalanan mor maskot."""

    SIZE = 96  # canvas kare boyutu

    def __init__(self, parent, bg_color=SURFACE_DARK):
        self.canvas = tk.Canvas(
            parent, width=self.SIZE, height=self.SIZE,
            bg=bg_color, highlightthickness=0, borderwidth=0,
        )
        self._t = 0
        self._blink_phase = 0  # 0=open, 1-3=blinking
        self._until_next_blink = random.randint(40, 100)

    def _draw(self, w, h, vy, blinking=False):
        c = self.canvas
        c.delete("all")
        cx = self.SIZE / 2
        cy = self.SIZE / 2 + vy + 4

        # Shadow ellipse (squashed when stretched up = smaller; bigger when squashed)
        squash_t = max(0, -vy / 5)  # stretching up reduces shadow
        shadow_w = w * (1.0 + squash_t * 0.5)
        c.create_oval(
            cx - shadow_w * 0.55, cy + h * 0.55,
            cx + shadow_w * 0.55, cy + h * 0.65,
            fill="#000000", outline="", stipple="gray25",
        )

        # Body (rounded)
        c.create_oval(
            cx - w * 0.5, cy - h * 0.5,
            cx + w * 0.5, cy + h * 0.5,
            fill=PURPLE_LIGHT, outline=PURPLE, width=2,
        )
        # Highlight (top-left lighter spot, simulates light source)
        c.create_oval(
            cx - w * 0.32, cy - h * 0.42,
            cx - w * 0.05, cy - h * 0.15,
            fill=PURPLE_LIGHTER, outline="",
        )
        # Eyes
        eye_y = cy - h * 0.12
        for dx in (-w * 0.2, w * 0.2):
            if blinking:
                # closed eye = horizontal line
                c.create_line(cx + dx - 5, eye_y, cx + dx + 5, eye_y,
                              fill="#1F2937", width=2, capstyle="round")
            else:
                # white of eye
                c.create_oval(cx + dx - 5, eye_y - 5, cx + dx + 5, eye_y + 5,
                              fill="#FFFFFF", outline="")
                # pupil
                c.create_oval(cx + dx - 2.4, eye_y - 2.4, cx + dx + 2.4, eye_y + 2.4,
                              fill="#1F2937", outline="")
                # catchlight
                c.create_oval(cx + dx - 1.4, eye_y - 2.6, cx + dx - 0.2, eye_y - 1.4,
                              fill="#FFFFFF", outline="")

        # Smile
        c.create_arc(
            cx - w * 0.18, cy + h * 0.05,
            cx + w * 0.18, cy + h * 0.32,
            start=200, extent=140, style="arc",
            outline="#1F2937", width=2,
        )
        # Cheek blush
        for dx in (-w * 0.34, w * 0.34):
            c.create_oval(cx + dx - 3, cy + 1, cx + dx + 3, cy + 5,
                          fill="#FBA5C2", outline="")

    def start(self):
        self._tick()

    def _tick(self):
        try:
            if not self.canvas.winfo_exists():
                return
        except Exception:
            return
        self._t = (self._t + 1) % 60
        ratio = self._t / 60.0
        squish = math.sin(ratio * 2 * math.pi)  # -1..+1
        # Rest size: 36px. Squish: width grows when squash, height grows when stretch.
        w = 36 + squish * (-4)   # 32..40
        h = 36 + squish * 6      # 30..42
        vy = -max(0, squish) * 5  # 0..-5

        # Blink logic
        self._until_next_blink -= 1
        blinking = False
        if self._blink_phase > 0:
            blinking = True
            self._blink_phase -= 1
        elif self._until_next_blink <= 0:
            self._blink_phase = 3  # 3 frames closed
            self._until_next_blink = random.randint(60, 140)

        self._draw(w, h, vy, blinking=blinking)
        self.canvas.after(40, self._tick)


# ---- Profile chip (top-right) ----------------------------------------------
class ProfileChip(ctk.CTkFrame):
    """Top-right kose chip'i: login durumu + hesap bilgisi + dropdown menu.

    Durumlar:
      - logged_in:  green dot, email/account name, ▼ menu (Open profile/Verify/Logout)
      - logged_out: red dot, 'Not logged in', inline 'Log in' button
      - verifying:  yellow dot, spinning text
      - unknown:    gray dot, '?'
    """

    def __init__(self, master, on_login, on_logout, on_open_profile, on_verify):
        super().__init__(master, corner_radius=18, height=40, fg_color=SURFACE_DARK)
        self.pack_propagate(False)
        self.on_login = on_login
        self.on_logout = on_logout
        self.on_open_profile = on_open_profile
        self.on_verify = on_verify
        self._state = "unknown"
        self._email = None

        self.dot = ctk.CTkLabel(
            self, text="●", font=("Segoe UI", 14), width=20, text_color=TEXT_DIM,
        )
        self.dot.pack(side="left", padx=(12, 4), pady=8)

        self.label = ctk.CTkLabel(
            self, text="", font=("Segoe UI", 11), anchor="w",
        )
        self.label.pack(side="left", padx=(0, 10), pady=8, fill="x", expand=True)

        # Action button: ▼ when logged_in, "Log in" when logged_out
        self.action_btn = ctk.CTkButton(
            self, text="▼", width=30, height=26, corner_radius=14,
            fg_color="transparent", hover_color=SURFACE_LIGHT,
            text_color="#FFFFFF", font=("Segoe UI", 11, "bold"),
            command=self._on_action_click,
        )
        self.action_btn.pack(side="right", padx=(0, 8), pady=7)

        self.set_state("unknown")

    def set_state(self, state: str, email: str | None = None):
        self._state = state
        self._email = email
        if state == "logged_in":
            self.dot.configure(text_color=SUCCESS)
            display = email if email else t("gui_profile_logged_in")
            # truncate long emails
            if email and len(display) > 28:
                display = display[:26] + "..."
            self.label.configure(text=display, text_color="#E5E7EB")
            self.action_btn.configure(text="▼", width=30, fg_color="transparent",
                                      hover_color=SURFACE_LIGHT)
            self.configure(width=240)
        elif state == "logged_out":
            self.dot.configure(text_color=DANGER)
            self.label.configure(text=t("gui_profile_logged_out"),
                                  text_color="#FCA5A5")
            self.action_btn.configure(
                text=t("gui_btn_login_now"), width=110,
                fg_color=PURPLE, hover_color=PURPLE_HOVER,
            )
            self.configure(width=300)
        elif state == "verifying":
            self.dot.configure(text_color=WARNING)
            self.label.configure(text=t("gui_profile_verifying"),
                                  text_color=TEXT_DIM)
            self.action_btn.configure(text="...", width=30, fg_color="transparent",
                                      hover_color=SURFACE_LIGHT)
            self.configure(width=200)
        else:  # unknown
            self.dot.configure(text_color=TEXT_DIM)
            self.label.configure(text=t("gui_profile_unknown"),
                                  text_color=TEXT_DIM)
            self.action_btn.configure(text="?", width=30, fg_color="transparent",
                                      hover_color=SURFACE_LIGHT)
            self.configure(width=180)

    def _on_action_click(self):
        if self._state == "logged_out":
            self.on_login()
            return
        if self._state == "verifying":
            return
        # Show dropdown menu
        self._show_menu()

    def _show_menu(self):
        m = tk.Menu(
            self, tearoff=0,
            bg=SURFACE_DARK, fg="#E5E7EB",
            activebackground=PURPLE, activeforeground="#FFFFFF",
            bd=0, font=("Segoe UI", 10),
        )
        if self._email:
            m.add_command(label=self._email, state="disabled")
            m.add_separator()
        m.add_command(label=t("gui_profile_menu_open"), command=self.on_open_profile)
        m.add_command(label=t("gui_profile_menu_verify"), command=self.on_verify)
        m.add_separator()
        m.add_command(label=t("gui_profile_menu_logout"), command=self.on_logout)
        try:
            x = self.winfo_rootx()
            y = self.winfo_rooty() + self.winfo_height()
            m.tk_popup(x, y)
        finally:
            try:
                m.grab_release()
            except Exception:
                pass


# ---- Task card --------------------------------------------------------------
class TaskCard(ctk.CTkFrame):
    def __init__(self, master, task: dict, on_run, on_edit, on_delete, on_toggle):
        super().__init__(master, corner_radius=10, fg_color=SURFACE_DARK)
        self.task = task
        self.on_run = on_run
        self.on_edit = on_edit
        self.on_delete = on_delete
        self.on_toggle = on_toggle

        left = ctk.CTkFrame(self, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=14, pady=12)

        title_row = ctk.CTkFrame(left, fg_color="transparent")
        title_row.pack(fill="x")

        enabled = task.get("enabled", True)
        ctk.CTkLabel(
            title_row, text="●", font=("Segoe UI", 16),
            text_color=SUCCESS if enabled else TEXT_DIM, width=18,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(
            title_row,
            text=task.get("name", "—") + (
                "  " + t("gui_task_card_disabled") if not enabled else ""
            ),
            font=("Segoe UI", 14, "bold"),
            anchor="w",
        ).pack(side="left")

        # Schedule summary chip — sağda mor metin
        ctk.CTkLabel(
            title_row, text="  " + schedule_summary(task),
            font=("Segoe UI", 12, "bold"), text_color=PURPLE, anchor="w",
        ).pack(side="left", padx=(12, 0))

        msg_text = task.get("message", "")
        if len(msg_text) > 80:
            msg_text = msg_text[:77] + "..."
        ctk.CTkLabel(
            left, text='"' + msg_text + '"',
            font=("Segoe UI", 11), text_color=TEXT_DIM, anchor="w",
            wraplength=520, justify="left",
        ).pack(fill="x", anchor="w", pady=(4, 0))

        # Status row: registered + mode badge
        status_row = ctk.CTkFrame(left, fg_color="transparent")
        status_row.pack(fill="x", anchor="w", pady=(4, 0))

        registered = is_scheduled_task_registered(task_scheduler_name(task["id"]))
        ctk.CTkLabel(
            status_row,
            text=("✓ " if registered else "✗ ") + (
                t("gui_task_card_registered") if registered
                else t("gui_task_card_not_registered")
            ),
            font=("Segoe UI", 10),
            text_color=SUCCESS if registered else WARNING, anchor="w",
        ).pack(side="left")

        # Mode badge
        mode = task.get("mode", "cli")
        if mode == "desktop":
            badge_text = "  🖥  Desktop UI"
            badge_color = "#7C3AED"
        else:
            badge_text = "  ⚡ CLI"
            badge_color = "#06B6D4"
        ctk.CTkLabel(
            status_row, text=badge_text,
            font=("Segoe UI", 10, "bold"),
            text_color=badge_color, anchor="w",
        ).pack(side="left", padx=(8, 0))

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.pack(side="right", padx=12, pady=12)

        ctk.CTkButton(
            right, text=t("gui_task_card_run"), width=110,
            fg_color=PURPLE, hover_color=PURPLE_HOVER,
            command=lambda: self.on_run(task),
        ).pack(side="top", pady=(0, 4))

        row2 = ctk.CTkFrame(right, fg_color="transparent")
        row2.pack(side="top")
        ctk.CTkButton(
            row2, text=t("gui_task_card_edit"), width=70, height=28,
            fg_color="#374151", hover_color="#4B5563",
            command=lambda: self.on_edit(task),
        ).pack(side="left", padx=(0, 4))
        toggle_text = (
            t("gui_task_card_disable") if enabled else t("gui_task_card_enable")
        )
        ctk.CTkButton(
            row2, text=toggle_text, width=82, height=28,
            fg_color="#374151", hover_color="#4B5563",
            command=lambda: self.on_toggle(task),
        ).pack(side="left", padx=(0, 4))
        ctk.CTkButton(
            row2, text=t("gui_task_card_delete"), width=58, height=28,
            fg_color="#7F1D1D", hover_color=DANGER,
            command=lambda: self.on_delete(task),
        ).pack(side="left")


# ---- Task dialog ------------------------------------------------------------
class TaskDialog(ctk.CTkToplevel):
    def __init__(self, master, task, on_save):
        super().__init__(master)
        self.on_save = on_save
        self.editing = task is not None
        self.task = dict(task) if task else dict(DEFAULT_TASK)
        if not self.editing:
            self.task["id"] = ""

        self.title(t("gui_task_dlg_edit") if self.editing else t("gui_task_dlg_new"))
        self.geometry("560x620")
        self.transient(master)
        try:
            self.grab_set()
        except Exception:
            pass

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=4, pady=4)

        ctk.CTkLabel(
            scroll, text=t("gui_task_dlg_edit") if self.editing else t("gui_task_dlg_new"),
            font=("Segoe UI", 16, "bold"),
        ).pack(pady=(16, 16))

        ctk.CTkLabel(scroll, text=t("gui_task_field_name"), anchor="w").pack(fill="x", padx=24)
        self.name_entry = ctk.CTkEntry(scroll, placeholder_text=t("gui_task_field_name_hint"))
        self.name_entry.pack(fill="x", padx=24, pady=(4, 12))
        self.name_entry.insert(0, self.task.get("name", ""))

        # ---- Schedule section ----
        ctk.CTkLabel(scroll, text=t("gui_task_field_schedule"), anchor="w",
                     font=("Segoe UI", 11, "bold"), text_color=PURPLE).pack(
            fill="x", padx=24, pady=(8, 4))

        # Schedule type segmented button
        self.schedule_type_var = self.task.get("schedule_type", "daily")
        self.schedule_seg = ctk.CTkSegmentedButton(
            scroll,
            values=[
                t("gui_task_schedule_daily"),
                t("gui_task_schedule_weekly"),
                t("gui_task_schedule_monthly"),
                t("gui_task_schedule_yearly"),
            ],
            command=self._on_schedule_type_changed,
            selected_color=PURPLE, selected_hover_color=PURPLE_HOVER,
        )
        self.schedule_seg.pack(fill="x", padx=24, pady=(0, 8))
        self.schedule_seg.set({
            "daily": t("gui_task_schedule_daily"),
            "weekly": t("gui_task_schedule_weekly"),
            "monthly": t("gui_task_schedule_monthly"),
            "yearly": t("gui_task_schedule_yearly"),
        }.get(self.schedule_type_var, t("gui_task_schedule_daily")))

        # Schedule details container — content swaps based on type
        self.schedule_body = ctk.CTkFrame(scroll, fg_color=SURFACE_DARK,
                                          corner_radius=10)
        self.schedule_body.pack(fill="x", padx=24, pady=(0, 12))

        # Common time field — always shown inside schedule_body
        # Lazy-built widgets — created in _refresh_schedule_body
        self.time_entry = None
        self.day_selector = None
        self.day_of_month_combo = None
        self.month_combo = None

        self._refresh_schedule_body()

        ctk.CTkLabel(scroll, text=t("gui_task_field_message"), anchor="w").pack(fill="x", padx=24)
        self.msg_entry = ctk.CTkTextbox(scroll, height=80)
        self.msg_entry.pack(fill="x", padx=24, pady=(4, 12))
        self.msg_entry.insert("1.0", self.task.get("message", ""))

        # ---- Mode selector ----
        ctk.CTkLabel(scroll, text=t("gui_task_field_mode"), anchor="w",
                      font=("Segoe UI", 11, "bold"), text_color=PURPLE).pack(
            fill="x", padx=24, pady=(8, 4))

        self.mode_var = tk.StringVar(value=self.task.get("mode", "cli"))

        self.mode_seg = ctk.CTkSegmentedButton(
            scroll,
            values=[t("gui_task_mode_cli"), t("gui_task_mode_desktop")],
            command=self._on_mode_changed,
            selected_color=PURPLE, selected_hover_color=PURPLE_HOVER,
        )
        self.mode_seg.pack(fill="x", padx=24, pady=(0, 4))
        self.mode_seg.set(
            t("gui_task_mode_cli") if self.mode_var.get() == "cli"
            else t("gui_task_mode_desktop")
        )

        self.mode_help_label = ctk.CTkLabel(
            scroll, text="", font=("Segoe UI", 10),
            text_color=TEXT_DIM, anchor="w", justify="left",
            wraplength=480,
        )
        self.mode_help_label.pack(fill="x", padx=24, pady=(0, 4))

        # Desktop sub-options
        self.desktop_options = ctk.CTkFrame(scroll, fg_color=SURFACE_DARK, corner_radius=8)
        self.new_chat_var = tk.BooleanVar(value=self.task.get("new_chat", True))
        ctk.CTkSwitch(
            self.desktop_options, text=t("gui_task_field_new_chat"),
            variable=self.new_chat_var, progress_color=PURPLE,
        ).pack(anchor="w", padx=14, pady=10)

        self.uia_warn_label = ctk.CTkLabel(
            scroll, text="", font=("Segoe UI", 10),
            text_color=WARNING, anchor="w", justify="left", wraplength=480,
        )

        self._refresh_mode_visuals()

        # Enabled
        self.enabled_var = tk.BooleanVar(value=self.task.get("enabled", True))
        ctk.CTkSwitch(scroll, text=t("gui_task_field_enabled"), variable=self.enabled_var,
                      progress_color=PURPLE).pack(anchor="w", padx=24, pady=(12, 16))

        # Buttons
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=24, pady=(8, 16))
        ctk.CTkButton(
            btn_row, text=t("gui_task_btn_cancel"),
            fg_color="#374151", hover_color="#4B5563",
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            btn_row, text=t("gui_task_btn_save"),
            fg_color=PURPLE, hover_color=PURPLE_HOVER,
            command=self._save,
        ).pack(side="right")

    def _on_schedule_type_changed(self, value):
        mapping = {
            t("gui_task_schedule_daily"): "daily",
            t("gui_task_schedule_weekly"): "weekly",
            t("gui_task_schedule_monthly"): "monthly",
            t("gui_task_schedule_yearly"): "yearly",
        }
        self.schedule_type_var = mapping.get(value, "daily")
        self._refresh_schedule_body()

    def _refresh_schedule_body(self):
        """schedule_type'a göre schedule_body içini yeniden çiz."""
        for w in self.schedule_body.winfo_children():
            w.destroy()

        # Time row — her zaman gösterilir
        time_row = ctk.CTkFrame(self.schedule_body, fg_color="transparent")
        time_row.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(time_row, text=t("gui_task_field_time"),
                     width=120, anchor="w").pack(side="left")
        self.time_entry = ctk.CTkEntry(time_row, placeholder_text="16:00", width=110)
        self.time_entry.pack(side="left")
        self.time_entry.insert(0, self.task.get("time", "16:00"))

        if self.schedule_type_var == "weekly":
            # Presets
            preset_row = ctk.CTkFrame(self.schedule_body, fg_color="transparent")
            preset_row.pack(fill="x", padx=14, pady=(8, 4))
            ctk.CTkButton(
                preset_row, text=t("gui_task_preset_weekdays"),
                width=100, height=26, fg_color="#374151", hover_color="#4B5563",
                font=("Segoe UI", 10),
                command=lambda: self.day_selector.set_days([0, 1, 2, 3, 4]),
            ).pack(side="left", padx=(0, 4))
            ctk.CTkButton(
                preset_row, text=t("gui_task_preset_weekend"),
                width=100, height=26, fg_color="#374151", hover_color="#4B5563",
                font=("Segoe UI", 10),
                command=lambda: self.day_selector.set_days([5, 6]),
            ).pack(side="left", padx=(0, 4))
            ctk.CTkButton(
                preset_row, text=t("gui_task_preset_everyday"),
                width=100, height=26, fg_color="#374151", hover_color="#4B5563",
                font=("Segoe UI", 10),
                command=lambda: self.day_selector.set_days([0, 1, 2, 3, 4, 5, 6]),
            ).pack(side="left")

            # Day buttons
            ctk.CTkLabel(self.schedule_body, text=t("gui_task_field_days"),
                         anchor="w").pack(fill="x", padx=14, pady=(8, 4))
            self.day_selector = DayOfWeekSelector(
                self.schedule_body,
                initial_days=self.task.get("days_of_week", [0, 1, 2, 3, 4, 5, 6]),
            )
            self.day_selector.pack(padx=14, pady=(0, 14), anchor="w")

        elif self.schedule_type_var == "monthly":
            row = ctk.CTkFrame(self.schedule_body, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=(6, 14))
            ctk.CTkLabel(row, text=t("gui_task_field_day_of_month"),
                         width=120, anchor="w").pack(side="left")
            self.day_of_month_combo = ctk.CTkComboBox(
                row, values=[str(i) for i in range(1, 32)], width=80,
                button_color=PURPLE, button_hover_color=PURPLE_HOVER,
            )
            self.day_of_month_combo.set(str(self.task.get("day_of_month", 1)))
            self.day_of_month_combo.pack(side="left")

        elif self.schedule_type_var == "yearly":
            row1 = ctk.CTkFrame(self.schedule_body, fg_color="transparent")
            row1.pack(fill="x", padx=14, pady=(6, 4))
            ctk.CTkLabel(row1, text=t("gui_task_field_month"),
                         width=120, anchor="w").pack(side="left")
            month_labels = [t(f"gui_month_{i}") for i in range(1, 13)]
            self.month_combo = ctk.CTkComboBox(
                row1, values=month_labels, width=160,
                button_color=PURPLE, button_hover_color=PURPLE_HOVER,
            )
            self.month_combo.set(month_labels[self.task.get("month_of_year", 1) - 1])
            self.month_combo.pack(side="left")

            row2 = ctk.CTkFrame(self.schedule_body, fg_color="transparent")
            row2.pack(fill="x", padx=14, pady=(4, 14))
            ctk.CTkLabel(row2, text=t("gui_task_field_day"),
                         width=120, anchor="w").pack(side="left")
            self.day_of_month_combo = ctk.CTkComboBox(
                row2, values=[str(i) for i in range(1, 32)], width=80,
                button_color=PURPLE, button_hover_color=PURPLE_HOVER,
            )
            self.day_of_month_combo.set(str(self.task.get("day_of_month", 1)))
            self.day_of_month_combo.pack(side="left")

        else:  # daily
            # Sadece time field zaten gösterildi — ekstra padding bottom
            ctk.CTkFrame(self.schedule_body, fg_color="transparent",
                          height=8).pack()

    def _on_mode_changed(self, value):
        if value == t("gui_task_mode_desktop"):
            self.mode_var.set("desktop")
        else:
            self.mode_var.set("cli")
        self._refresh_mode_visuals()

    def _refresh_mode_visuals(self):
        if self.mode_var.get() == "desktop":
            self.mode_help_label.configure(text=t("gui_task_mode_help_desktop"))
            self.desktop_options.pack(fill="x", padx=24, pady=(4, 4), after=self.mode_help_label)
            # UIA available?
            if not _UIA_AVAILABLE:
                self.uia_warn_label.configure(text="⚠ " + t("gui_task_mode_unavailable"))
                self.uia_warn_label.pack(fill="x", padx=24, pady=(2, 4), after=self.desktop_options)
            else:
                # Check if Claude Desktop is running RIGHT NOW (informational)
                running = False
                try:
                    if _uia is not None:
                        running = _uia.is_claude_desktop_running()
                except Exception:
                    pass
                if not running:
                    self.uia_warn_label.configure(text="⚠ " + t("gui_task_desktop_not_running"))
                    self.uia_warn_label.pack(fill="x", padx=24, pady=(2, 4), after=self.desktop_options)
                else:
                    self.uia_warn_label.pack_forget()
        else:
            self.mode_help_label.configure(text=t("gui_task_mode_help_cli"))
            self.desktop_options.pack_forget()
            self.uia_warn_label.pack_forget()

    def _save(self):
        name = self.name_entry.get().strip()
        time_str = self.time_entry.get().strip()
        message = self.msg_entry.get("1.0", "end").strip()

        if not name:
            messagebox.showerror(t("gui_dialog_error"), t("gui_task_validation_name"))
            return
        if not validate_time(time_str):
            messagebox.showerror(t("gui_dialog_error"), t("gui_task_validation_time"))
            return
        if not message:
            messagebox.showerror(t("gui_dialog_error"), t("gui_task_validation_message"))
            return

        # Schedule type'a göre validate + topla
        schedule_type = self.schedule_type_var
        if schedule_type == "weekly":
            days = self.day_selector.get_days() if self.day_selector else []
            if not days:
                messagebox.showerror(t("gui_dialog_error"),
                                     t("gui_task_validation_days"))
                return
            self.task["days_of_week"] = days
        elif schedule_type == "monthly":
            try:
                day = int(self.day_of_month_combo.get())
            except (TypeError, ValueError):
                day = 1
            if day < 1 or day > 31:
                messagebox.showerror(t("gui_dialog_error"),
                                     t("gui_task_validation_day_of_month"))
                return
            self.task["day_of_month"] = day
        elif schedule_type == "yearly":
            try:
                day = int(self.day_of_month_combo.get())
            except (TypeError, ValueError):
                day = 1
            if day < 1 or day > 31:
                messagebox.showerror(t("gui_dialog_error"),
                                     t("gui_task_validation_day_of_month"))
                return
            self.task["day_of_month"] = day
            month_labels = [t(f"gui_month_{i}") for i in range(1, 13)]
            try:
                month_idx = month_labels.index(self.month_combo.get()) + 1
            except ValueError:
                month_idx = 1
            self.task["month_of_year"] = month_idx

        self.task["schedule_type"] = schedule_type
        self.task["name"] = name
        self.task["time"] = time_str
        self.task["message"] = message
        self.task["enabled"] = self.enabled_var.get()
        self.task["mode"] = self.mode_var.get()
        self.task["new_chat"] = self.new_chat_var.get()
        if not self.task.get("id"):
            self.task["id"] = new_task_id()

        self.on_save(self.task, self.editing)
        self.destroy()


# ---- Tasks page -------------------------------------------------------------
class TasksPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=4, pady=(8, 4))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            title_col, text=t("gui_tasks_title"),
            font=("Segoe UI", 22, "bold"), anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col, text=t("gui_tasks_subtitle"),
            font=("Segoe UI", 11), text_color=TEXT_DIM, anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        ctk.CTkButton(
            header, text=t("gui_tasks_add"), width=130, height=36,
            fg_color=PURPLE, hover_color=PURPLE_HOVER,
            font=("Segoe UI", 12, "bold"),
            command=self._on_add,
        ).pack(side="right", padx=(8, 0))

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=2, pady=8)

    def refresh(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        cfg = load_config()
        tasks = cfg.get("tasks", [])
        if not tasks:
            empty = ctk.CTkFrame(self.list_frame, fg_color=SURFACE_DARK, corner_radius=12)
            empty.pack(fill="x", padx=8, pady=20, ipady=40)
            ctk.CTkLabel(
                empty, text=t("gui_tasks_empty"),
                font=("Segoe UI", 13), text_color=TEXT_DIM,
            ).pack(pady=20)
            return
        for task in tasks:
            card = TaskCard(
                self.list_frame, task,
                on_run=self._on_run, on_edit=self._on_edit,
                on_delete=self._on_delete, on_toggle=self._on_toggle,
            )
            card.pack(fill="x", padx=4, pady=6)

    def _on_add(self):
        TaskDialog(self.app.root, None, on_save=self._save_task)

    def _on_edit(self, task):
        TaskDialog(self.app.root, task, on_save=self._save_task)

    def _save_task(self, task, editing):
        cfg = load_config()
        tasks = cfg.get("tasks", [])
        if editing:
            for i, t_ in enumerate(tasks):
                if t_["id"] == task["id"]:
                    tasks[i] = task
                    break
        else:
            tasks.append(task)
        cfg["tasks"] = tasks
        save_config(cfg)

        def reg():
            unregister_app_task(task["id"])
            if task.get("enabled", True):
                register_app_task(task)
            self.app.root.after(0, self.refresh)
            self.app.refresh_tray_menu()
        threading.Thread(target=reg, daemon=True).start()

    def _on_delete(self, task):
        if not messagebox.askyesno(
            t("gui_dialog_confirm"),
            t("gui_task_confirm_delete", task.get("name", "")),
        ):
            return
        cfg = load_config()
        cfg["tasks"] = [t_ for t_ in cfg.get("tasks", []) if t_["id"] != task["id"]]
        save_config(cfg)

        def cleanup():
            unregister_app_task(task["id"])
            self.app.root.after(0, self.refresh)
            self.app.refresh_tray_menu()
        threading.Thread(target=cleanup, daemon=True).start()

    def _on_toggle(self, task):
        task["enabled"] = not task.get("enabled", True)
        self._save_task(task, editing=True)

    def _on_run(self, task):
        self.app.run_task_now(task)


# ---- Settings page ----------------------------------------------------------
class SettingsPage(ctk.CTkFrame):
    """Settings — tray autostart artik gizli (her zaman acik), sadece gercek
    kullanici tercihleri burada."""

    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.cfg = load_config()
        self._build()

    def _build(self):
        for w in self.winfo_children():
            w.destroy()

        ctk.CTkLabel(
            self, text=t("gui_settings_title"),
            font=("Segoe UI", 22, "bold"), anchor="w",
        ).pack(anchor="w", pady=(8, 16))

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        # Appearance
        ap = self._section(scroll, t("gui_settings_section_appearance"))
        row = ctk.CTkFrame(ap, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(8, 4))
        ctk.CTkLabel(row, text=t("gui_settings_appearance_mode"),
                     width=240, anchor="w").pack(side="left")
        self.appearance_var = ctk.StringVar(value=self.cfg.get("appearance_mode", "dark"))
        seg = ctk.CTkSegmentedButton(
            row,
            values=[t("gui_settings_appearance_dark"),
                    t("gui_settings_appearance_light"),
                    t("gui_settings_appearance_system")],
            command=self._on_appearance_changed,
            selected_color=PURPLE,
        )
        # Initial selection
        mode_label_map = {
            "dark": t("gui_settings_appearance_dark"),
            "light": t("gui_settings_appearance_light"),
            "system": t("gui_settings_appearance_system"),
        }
        seg.set(mode_label_map.get(self.cfg.get("appearance_mode", "dark"),
                                    t("gui_settings_appearance_dark")))
        seg.pack(side="left")

        row = ctk.CTkFrame(ap, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(8, 12))
        ctk.CTkLabel(row, text=t("gui_settings_lang"), width=240, anchor="w").pack(side="left")
        self.lang_var = ctk.StringVar(value=self.cfg.get("language", "en"))
        ctk.CTkComboBox(
            row, values=["en", "tr"], variable=self.lang_var, width=120,
            state="readonly", button_color=PURPLE, button_hover_color=PURPLE_HOVER,
        ).pack(side="left")

        # Behavior
        bv = self._section(scroll, t("gui_settings_section_behavior"))
        self.wake_var = tk.BooleanVar(value=self.cfg.get("wake_computer", True))
        ctk.CTkSwitch(
            bv, text=t("gui_settings_wake_label"),
            variable=self.wake_var, progress_color=PURPLE,
        ).pack(anchor="w", padx=18, pady=(8, 4))

        self.catch_up_var = tk.BooleanVar(value=self.cfg.get("enable_catch_up", True))
        ctk.CTkSwitch(
            bv, text=t("gui_settings_catch_up_label"),
            variable=self.catch_up_var, progress_color=PURPLE,
        ).pack(anchor="w", padx=18, pady=4)

        self.skip_active_var = tk.BooleanVar(value=self.cfg.get("skip_if_active_session", True))
        ctk.CTkSwitch(
            bv, text=t("gui_settings_skip_active_label"),
            variable=self.skip_active_var, progress_color=PURPLE,
        ).pack(anchor="w", padx=18, pady=4)

        # Lookback hours row
        lookback_row = ctk.CTkFrame(bv, fg_color="transparent")
        lookback_row.pack(fill="x", padx=36, pady=(0, 4))
        ctk.CTkLabel(
            lookback_row, text=t("gui_settings_lookback_hours"),
            font=("Segoe UI", 10), text_color=TEXT_DIM, anchor="w",
        ).pack(side="left", padx=(0, 8))
        self.lookback_var = tk.StringVar(value=str(self.cfg.get("active_lookback_hours", 4)))
        ctk.CTkEntry(
            lookback_row, textvariable=self.lookback_var, width=50,
        ).pack(side="left")

        self.usage_panel_var = tk.BooleanVar(value=self.cfg.get("show_usage_panel", False))
        ctk.CTkSwitch(
            bv, text=t("gui_settings_usage_panel_label"),
            variable=self.usage_panel_var, progress_color=PURPLE,
        ).pack(anchor="w", padx=18, pady=(4, 12))

        # Advanced
        ad = self._section(scroll, t("gui_settings_section_advanced"))
        ctk.CTkLabel(ad, text=t("gui_settings_claude_path_label"), anchor="w").pack(
            anchor="w", padx=18, pady=(8, 4))
        path_row = ctk.CTkFrame(ad, fg_color="transparent")
        path_row.pack(fill="x", padx=18, pady=(0, 12))
        self.claude_path_var = tk.StringVar(value=self.cfg.get("claude_command", ""))
        ctk.CTkEntry(
            path_row, textvariable=self.claude_path_var,
            placeholder_text=find_claude_command() or "",
        ).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            path_row, text=t("gui_settings_claude_path_browse"), width=80,
            fg_color="#374151", hover_color="#4B5563",
            command=self._browse_claude,
        ).pack(side="left", padx=(8, 0))

        # Save row
        save_row = ctk.CTkFrame(scroll, fg_color="transparent")
        save_row.pack(fill="x", pady=(20, 8))
        self.save_status = ctk.CTkLabel(
            save_row, text="", text_color=TEXT_DIM, font=("Segoe UI", 11)
        )
        self.save_status.pack(side="left", padx=18)
        ctk.CTkButton(
            save_row, text=t("gui_settings_save"),
            fg_color=PURPLE, hover_color=PURPLE_HOVER,
            font=("Segoe UI", 12, "bold"), height=36, width=160,
            command=self._on_save,
        ).pack(side="right", padx=18)

        ctk.CTkLabel(
            scroll, text=t("gui_settings_restart_hint"),
            text_color=TEXT_DIM, font=("Segoe UI", 10),
            wraplength=620, justify="left",
        ).pack(anchor="w", padx=18, pady=(4, 16))

    def _section(self, parent, title):
        sec = ctk.CTkFrame(parent, fg_color=SURFACE_DARK, corner_radius=10)
        sec.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(
            sec, text=title, font=("Segoe UI", 13, "bold"), anchor="w",
            text_color=PURPLE,
        ).pack(anchor="w", padx=18, pady=(12, 0))
        return sec

    def _on_appearance_changed(self, value):
        mapping = {
            t("gui_settings_appearance_dark"): "dark",
            t("gui_settings_appearance_light"): "light",
            t("gui_settings_appearance_system"): "system",
        }
        mode = mapping.get(value, "dark")
        ctk.set_appearance_mode(mode)
        self.appearance_var.set(mode)

    def _browse_claude(self):
        path = filedialog.askopenfilename(
            filetypes=[("Executable", "*.exe"), ("All files", "*.*")],
        )
        if path:
            self.claude_path_var.set(path)

    def _on_save(self):
        cfg = load_config()
        cfg["appearance_mode"] = self.appearance_var.get()
        cfg["language"] = self.lang_var.get()
        cfg["wake_computer"] = self.wake_var.get()
        cfg["claude_command"] = self.claude_path_var.get().strip()
        cfg["enable_catch_up"] = self.catch_up_var.get()
        cfg["skip_if_active_session"] = self.skip_active_var.get()
        try:
            cfg["active_lookback_hours"] = max(1, int(float(self.lookback_var.get())))
        except (TypeError, ValueError):
            cfg["active_lookback_hours"] = 4
        prev_panel = cfg.get("show_usage_panel", False)
        cfg["show_usage_panel"] = self.usage_panel_var.get()
        save_config(cfg)
        set_lang(cfg["language"])

        # Usage panel toggle uyguluyoruz
        if cfg["show_usage_panel"] and not prev_panel:
            try:
                self.app._open_usage_panel()
            except Exception:
                logging.exception("open usage panel failed")
        elif (not cfg["show_usage_panel"]) and prev_panel:
            try:
                self.app._close_usage_panel()
            except Exception:
                logging.exception("close usage panel failed")

        self.save_status.configure(text=t("gui_settings_saved"))
        self.after(3000, lambda: self.save_status.configure(text=""))


# ---- Logs page --------------------------------------------------------------
class LogsPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._log_size = 0
        self._build()

    def _build(self):
        for w in self.winfo_children():
            w.destroy()

        ctk.CTkLabel(
            self, text=t("gui_logs_title"),
            font=("Segoe UI", 22, "bold"), anchor="w",
        ).pack(anchor="w", pady=(8, 4))
        ctk.CTkLabel(
            self, text=t("gui_logs_subtitle"),
            font=("Segoe UI", 11), text_color=TEXT_DIM, anchor="w",
        ).pack(anchor="w")

        tb = ctk.CTkFrame(self, fg_color="transparent")
        tb.pack(fill="x", pady=(12, 8))
        ctk.CTkButton(
            tb, text=t("gui_logs_btn_clear"), width=110, height=30,
            fg_color="#7F1D1D", hover_color=DANGER, command=self._clear,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            tb, text=t("gui_logs_btn_open_file"), width=120, height=30,
            fg_color="#374151", hover_color="#4B5563", command=self._open_file,
        ).pack(side="left", padx=(0, 6))
        self.autoscroll_var = tk.BooleanVar(value=True)
        ctk.CTkSwitch(
            tb, text=t("gui_logs_autoscroll"),
            variable=self.autoscroll_var, progress_color=PURPLE,
        ).pack(side="left", padx=(12, 0))

        text_wrap = ctk.CTkFrame(self, fg_color=SURFACE_DARKER, corner_radius=10)
        text_wrap.pack(fill="both", expand=True)
        self.text = tk.Text(
            text_wrap, wrap="word", state="disabled",
            font=("Consolas", 10),
            bg=SURFACE_DARKER, fg="#E5E7EB",
            insertbackground="#E5E7EB",
            highlightthickness=0, borderwidth=0,
            padx=14, pady=10,
        )
        sb = ctk.CTkScrollbar(text_wrap, command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.tag_configure("error", foreground=DANGER)
        self.text.tag_configure("warning", foreground=WARNING)
        self.text.tag_configure("info", foreground="#A5B4FC")

        self._log_size = 0
        if LOG_PATH.exists():
            try:
                with open(LOG_PATH, "r", encoding="utf-8", errors="replace") as f:
                    data = f.read()
                self._log_size = LOG_PATH.stat().st_size
                self._append(data)
            except Exception:
                pass

    def _append(self, data):
        self.text.configure(state="normal")
        for line in data.splitlines(keepends=True):
            tag = ()
            lower = line.lower()
            if "[error]" in lower:
                tag = ("error",)
            elif "[warning]" in lower:
                tag = ("warning",)
            elif "[info]" in lower:
                tag = ("info",)
            self.text.insert("end", line, tag)
        self.text.configure(state="disabled")
        if self.autoscroll_var.get():
            self.text.see("end")

    def tail_step(self):
        try:
            if LOG_PATH.exists():
                size = LOG_PATH.stat().st_size
                if size < self._log_size:
                    self._log_size = 0
                    self.text.configure(state="normal")
                    self.text.delete("1.0", "end")
                    self.text.configure(state="disabled")
                if size > self._log_size:
                    with open(LOG_PATH, "r", encoding="utf-8", errors="replace") as f:
                        f.seek(self._log_size)
                        data = f.read()
                    self._log_size = size
                    self._append(data)
        except Exception:
            pass

    def _clear(self):
        if not messagebox.askyesno(t("gui_dialog_confirm"), t("gui_logs_confirm_clear")):
            return
        try:
            with open(LOG_PATH, "w", encoding="utf-8") as f:
                f.write("")
            self._log_size = 0
            self.text.configure(state="normal")
            self.text.delete("1.0", "end")
            self.text.configure(state="disabled")
        except Exception as e:
            messagebox.showerror(t("gui_dialog_error"), str(e))

    def _open_file(self):
        if not LOG_PATH.exists():
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            LOG_PATH.touch()
        if sys.platform == "win32":
            os.startfile(str(LOG_PATH))


# ---- About page -------------------------------------------------------------
class AboutPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app

        ctk.CTkLabel(
            self, text=t("gui_about_title"),
            font=("Segoe UI", 22, "bold"), anchor="w",
        ).pack(anchor="w", pady=(8, 4))
        ctk.CTkLabel(
            self, text=t("gui_about_version", APP_VERSION),
            font=("Segoe UI", 12), text_color=PURPLE, anchor="w",
        ).pack(anchor="w", pady=(0, 12))

        body = ctk.CTkFrame(self, fg_color=SURFACE_DARK, corner_radius=10)
        body.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(
            body, text=t("gui_about_description"),
            font=("Segoe UI", 12), text_color="#D1D5DB",
            wraplength=620, justify="left", anchor="w",
        ).pack(padx=18, pady=14)

        info = ctk.CTkFrame(self, fg_color=SURFACE_DARK, corner_radius=10)
        info.pack(fill="x", pady=(8, 0))
        for label_key, value in [
            ("gui_about_claude", find_claude_command() or t("status_not_found")),
            ("gui_about_config", str(CONFIG_PATH)),
            ("gui_about_log", str(LOG_PATH)),
        ]:
            row = ctk.CTkFrame(info, fg_color="transparent")
            row.pack(fill="x", padx=18, pady=4)
            ctk.CTkLabel(
                row, text=t(label_key), width=140, anchor="w",
                font=("Segoe UI", 11, "bold"), text_color=PURPLE,
            ).pack(side="left")
            ctk.CTkLabel(
                row, text=value, anchor="w",
                font=("Consolas", 10), text_color="#D1D5DB",
            ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            self, text=t("gui_about_open_folder"), width=160, height=32,
            fg_color="#374151", hover_color="#4B5563",
            command=lambda: os.startfile(str(APPDATA)),
        ).pack(anchor="w", pady=14)


# ---- Tray icon image (PIL) --------------------------------------------------
def _tray_icon_image():
    if Image is None:
        return None
    base = getattr(sys, "_MEIPASS", None)
    candidates = []
    if base:
        candidates.append(Path(base) / "assets" / "app_64.png")
        candidates.append(Path(base) / "assets" / "app.png")
    here = Path(__file__).parent / "assets"
    candidates.append(here / "app_64.png")
    candidates.append(here / "app.png")
    for p in candidates:
        try:
            if p.exists():
                return Image.open(str(p))
        except Exception:
            pass
    # fallback
    from PIL import ImageDraw
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((4, 4, 60, 60), fill=(124, 58, 237, 255))
    d.arc((16, 16, 48, 48), start=45, end=315, fill=(255, 255, 255, 240), width=5)
    return img


# ---- Main app ---------------------------------------------------------------
class SchedulerApp:
    """Tek surec: tkinter mainloop + pystray thread.
    GUI penceresinin X butonu tray'e gizler; tray Quit gercekten kapatir."""

    def __init__(self, start_in_tray: bool = False):
        # Logging'i hemen baslat — tray/window hatalari log'a dussun
        setup_logging()
        logging.info("GUI starting (start_in_tray=%s)", start_in_tray)

        cfg = load_config()
        try:
            cleanup_legacy_tasks()
        except Exception:
            pass

        # Defensive: tray autostart yoksa sessizce kur (artik Settings'ten cikarildi).
        # Aynı zamanda eski scheduled-task tabanlı autostart'tan registry'ye migrate eder.
        try:
            if not is_tray_autostart_enabled():
                threading.Thread(target=install_tray_logon, daemon=True).start()
            elif is_scheduled_task_registered(TRAY_TASK_NAME):
                # Hem eski hem yeni var → eskiyi temizle, yeniye geç
                threading.Thread(target=install_tray_logon, daemon=True).start()
        except Exception:
            pass

        ctk.set_appearance_mode(cfg.get("appearance_mode", "dark"))
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title(t("gui_app_title"))
        self.root.geometry("980x700")
        self.root.minsize(900, 620)

        ico = asset_path("app.ico")
        if ico.exists():
            try:
                self.root.iconbitmap(str(ico))
            except Exception:
                pass

        self.root.configure(fg_color=SURFACE_DARKER)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.tray_icon = None
        self._tray_thread = None
        self._quitting = False

        # Splash before UI ready
        self.root.withdraw()
        self.splash = Splash(self.root)
        self._start_in_tray = start_in_tray
        self.root.after(900, self._after_splash)

    def _after_splash(self):
        try:
            self.splash.destroy()
        except Exception:
            pass

        self._build_ui()

        # Window goster ya da gizle
        if self._start_in_tray:
            # Logon trigger akisi: window gizli, tray'de bekle
            self.root.withdraw()
        else:
            self.root.deiconify()

        # Tray icon'unu arka planda baslat
        self._start_tray_thread()

        # Background auto-verify
        self.root.after(300, self._kick_auto_verify)
        # Log tail polling
        self.root.after(1000, self._poll_log)
        # Catch-up missed tasks (GUI ilk açıldığında bir kere)
        self.root.after(2500, self._run_catch_up)
        # Usage panel (kullanıcı settings'te aktif ettiyse)
        cfg_now = load_config()
        if cfg_now.get("show_usage_panel", False):
            self.root.after(1500, self._open_usage_panel)

    # ---- UI build -----------------------------------------------------------
    def _build_ui(self):
        self.root.grid_columnconfigure(0, weight=0)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self.root, width=240, corner_radius=0,
                                     fg_color=SURFACE_DARK)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.grid_propagate(False)

        # Sidebar header: jelly mascot + branding
        header = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=(20, 8))

        # Mascot kutusu
        mascot_box = ctk.CTkFrame(
            header, fg_color=SURFACE_DARKER, corner_radius=12,
            width=104, height=104,
        )
        mascot_box.pack(pady=(0, 12))
        mascot_box.pack_propagate(False)

        self.mascot = JellyMascot(mascot_box, bg_color=SURFACE_DARKER)
        self.mascot.canvas.pack(expand=True)
        self.mascot.start()

        # Branding text
        ctk.CTkLabel(
            header, text="Claude Scheduler",
            font=("Segoe UI", 16, "bold"), text_color=PURPLE,
        ).pack()
        ctk.CTkLabel(
            header, text="v" + APP_VERSION,
            font=("Segoe UI", 10), text_color=TEXT_DIM,
        ).pack(pady=(0, 12))

        # Nav buttons
        self.nav_buttons = {}
        for key, label_key, icon in [
            ("tasks", "gui_nav_tasks", "📋"),
            ("settings", "gui_nav_settings", "⚙"),
            ("logs", "gui_nav_logs", "📝"),
            ("about", "gui_nav_about", "ⓘ"),
        ]:
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}   {t(label_key)}",
                anchor="w", height=42, corner_radius=8,
                fg_color="transparent", hover_color=SURFACE_LIGHT,
                font=("Segoe UI", 13),
                command=lambda k=key: self.show_page(k),
            )
            btn.pack(fill="x", padx=12, pady=2)
            self.nav_buttons[key] = btn

        # Content area
        self.content = ctk.CTkFrame(self.root, fg_color=SURFACE_DARKER)
        self.content.grid(row=0, column=1, sticky="nsew", padx=18, pady=18)
        self.content.grid_rowconfigure(1, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # Top bar: profile chip on the right
        topbar = ctk.CTkFrame(self.content, fg_color="transparent")
        topbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        topbar.grid_columnconfigure(0, weight=1)

        self.profile_chip = ProfileChip(
            topbar,
            on_login=self._on_login_clicked,
            on_logout=self._on_logout_clicked,
            on_open_profile=self._on_open_profile_clicked,
            on_verify=self._on_verify_clicked,
        )
        self.profile_chip.grid(row=0, column=1, sticky="e", padx=4)

        # Page container
        self.page_container = ctk.CTkFrame(self.content, fg_color="transparent")
        self.page_container.grid(row=1, column=0, sticky="nsew")
        self.page_container.grid_rowconfigure(0, weight=1)
        self.page_container.grid_columnconfigure(0, weight=1)

        self.pages = {
            "tasks": TasksPage(self.page_container, self),
            "settings": SettingsPage(self.page_container, self),
            "logs": LogsPage(self.page_container, self),
            "about": AboutPage(self.page_container, self),
        }
        for p in self.pages.values():
            p.grid(row=0, column=0, sticky="nsew")

        self.show_page("tasks")

    def show_page(self, key):
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=SURFACE_LIGHT, text_color=PURPLE)
            else:
                btn.configure(fg_color="transparent",
                              text_color=("#FFFFFF", "#FFFFFF"))
        page = self.pages[key]
        page.tkraise()
        if key == "tasks":
            page.refresh()
        elif key == "logs":
            page._build()

    # ---- Auth flow ----------------------------------------------------------
    def _kick_auto_verify(self):
        """Splash kapanır kapanmaz arka plan thread'inde sessiz auth kontrolü."""
        cfg = load_config()
        prev_verified = cfg.get("auth_verified", False)
        # Once mevcut state'i goster (cached bilgi)
        if prev_verified:
            email = self._read_account_email()
            self.profile_chip.set_state("logged_in", email=email)
        else:
            self.profile_chip.set_state("verifying")

        threading.Thread(target=self._do_verify, daemon=True).start()

    def _read_account_email(self):
        try:
            info = find_claude_account_info()
            return info.get("email")
        except Exception:
            return None

    def _do_verify(self):
        cfg = load_config()
        claude_cmd = find_claude_command(cfg.get("claude_command", ""))
        if not claude_cmd:
            self.root.after(0, lambda: self.profile_chip.set_state("logged_out"))
            return
        result = run_claude_message("ping", claude_cmd, timeout=15)
        if result.get("ok"):
            cfg["auth_verified"] = True
            save_config(cfg)
            email = self._read_account_email()
            self.root.after(0, lambda: self.profile_chip.set_state("logged_in", email=email))
        elif result.get("not_logged_in"):
            cfg["auth_verified"] = False
            save_config(cfg)
            self.root.after(0, lambda: self.profile_chip.set_state("logged_out"))
        else:
            # Belirsiz hata — durumu degistirme
            self.root.after(0, lambda: self.profile_chip.set_state("unknown"))

    def _on_login_clicked(self):
        cfg = load_config()
        claude_cmd = find_claude_command(cfg.get("claude_command", ""))
        if not claude_cmd:
            messagebox.showerror(t("tray_login_failed_title"),
                                 t("tray_login_failed_msg"))
            return
        try:
            subprocess.Popen(
                [claude_cmd], creationflags=CREATE_NEW_CONSOLE,
                cwd=str(Path.home()),
            )
        except Exception as e:
            messagebox.showerror(t("gui_dialog_error"), str(e))
            return
        messagebox.showinfo(
            t("tray_login_started_title"), t("tray_login_started_msg"),
        )
        self.root.after(30000, self._kick_auto_verify)

    def _on_logout_clicked(self):
        if not messagebox.askyesno(
            t("gui_profile_logout_confirm_title"),
            t("gui_profile_logout_confirm_msg"),
        ):
            return
        # Tıpkı login gibi yeni terminal aç — kullanıcı /logout yazsın
        cfg = load_config()
        claude_cmd = find_claude_command(cfg.get("claude_command", ""))
        if not claude_cmd:
            messagebox.showerror(t("tray_login_failed_title"),
                                 t("tray_login_failed_msg"))
            return
        try:
            subprocess.Popen(
                [claude_cmd], creationflags=CREATE_NEW_CONSOLE,
                cwd=str(Path.home()),
            )
        except Exception as e:
            messagebox.showerror(t("gui_dialog_error"), str(e))
            return
        # auth_verified'i hemen düşür ki kullanıcı feedback alsın
        cfg["auth_verified"] = False
        save_config(cfg)
        self.profile_chip.set_state("logged_out")
        # 20s sonra re-verify (kullanıcı /logout yapmış olmalı)
        self.root.after(20000, self._kick_auto_verify)

    def _on_open_profile_clicked(self):
        try:
            webbrowser.open("https://claude.ai/settings/profile")
        except Exception as e:
            messagebox.showerror(t("gui_dialog_error"), str(e))

    def _on_verify_clicked(self):
        """Profile dropdown'dan manuel verify tetikle."""
        self.profile_chip.set_state("verifying")
        threading.Thread(target=self._do_verify, daemon=True).start()

    # ---- Task running -------------------------------------------------------
    def run_task_now(self, task):
        threading.Thread(target=self._run_task_thread, args=(task,), daemon=True).start()

    def _run_task_thread(self, task):
        rc = run_task_by_id(task["id"])
        # auth state config'ten okunup banner guncellenir
        self.root.after(0, self._refresh_auth_from_config)
        self.root.after(0, self.pages["tasks"].refresh)

    def _refresh_auth_from_config(self):
        cfg = load_config()
        if cfg.get("auth_verified"):
            email = self._read_account_email()
            self.profile_chip.set_state("logged_in", email=email)
        else:
            self.profile_chip.set_state("logged_out")

    # ---- Log polling --------------------------------------------------------
    def _poll_log(self):
        try:
            self.pages["logs"].tail_step()
        except Exception:
            pass
        self.root.after(1000, self._poll_log)

    # ---- Tray entegrasyonu --------------------------------------------------
    def _start_tray_thread(self):
        if pystray is None:
            logging.warning("pystray module not available — tray icon disabled.")
            return

        try:
            icon_img = _tray_icon_image()
        except Exception as e:
            logging.exception("Tray icon image load failed: %s", e)
            icon_img = None

        if icon_img is None:
            logging.error("Tray icon image is None — pystray cannot show icon.")
            return

        try:
            self.tray_icon = pystray.Icon(
                "ClaudeScheduler",
                icon=icon_img,
                title=t("gui_app_title"),
                menu=self._build_tray_menu(),
            )
        except Exception as e:
            logging.exception("pystray.Icon construction failed: %s", e)
            return

        def setup(icon):
            # Bazı pystray versiyonlarında icon explicit olarak görünür yapılmazsa
            # Shell_NotifyIcon NIM_ADD'i izlenmiyor. Bu satır bunu garanti eder.
            try:
                icon.visible = True
                logging.info("Tray icon registered and visible.")
            except Exception as e:
                logging.exception("Tray icon visibility setup failed: %s", e)

        def run_icon():
            try:
                self.tray_icon.run(setup=setup)
            except Exception as e:
                logging.exception("Tray icon run loop failed: %s", e)

        self._tray_thread = threading.Thread(target=run_icon, daemon=True)
        self._tray_thread.start()

    def _build_tray_menu(self):
        if pystray is None:
            return None
        from pystray import MenuItem, Menu

        def schedule(fn, *args):
            return lambda icon, item: self.root.after(0, lambda: fn(*args))

        # Tasks submenu — dinamik
        cfg = load_config()
        tasks = cfg.get("tasks", [])
        task_items = []
        if not tasks:
            task_items.append(MenuItem(t("gui_tasks_empty"), None, enabled=False))
        else:
            # NOTE: pystray _assert_action argcount > 2 ise ValueError firlatir.
            # Default-arg ile closure capture (lambda i, it, tid=tid:) co_argcount=3
            # yapip patlatir. Bu yüzden helper fabrika ile callback üretiyoruz —
            # dis fonksiyon scope'u tid'i kapatir, callback iki argumanli kalir.
            def _make_task_runner(task_id):
                def _cb(icon, item):
                    threading.Thread(
                        target=run_task_by_id, args=(task_id,), daemon=True,
                    ).start()
                return _cb

            for tk_ in tasks[:10]:
                label = f"{tk_.get('name', '?')}  ·  {schedule_summary(tk_)}"
                if not tk_.get("enabled", True):
                    label += "  " + t("gui_task_card_disabled")
                task_items.append(MenuItem(label, _make_task_runner(tk_["id"])))

        return Menu(
            MenuItem(t("gui_app_title"), None, enabled=False),
            MenuItem(
                t("gui_tasks_count", len(tasks)),
                None, enabled=False,
            ),
            Menu.SEPARATOR,
            MenuItem(
                t("tray_menu_open_window"),
                schedule(self._show_window),
                default=True,
            ),
            MenuItem(
                t("gui_btn_run_now"),
                lambda icon, item: threading.Thread(
                    target=run_all_open_tasks, daemon=True
                ).start(),
            ),
            MenuItem(
                t("gui_btn_login"),
                schedule(self._on_login_clicked),
            ),
            Menu.SEPARATOR,
            MenuItem(t("gui_nav_tasks"), Menu(*task_items)),
            Menu.SEPARATOR,
            MenuItem(
                t("gui_btn_open_log_file"),
                lambda icon, item: self.root.after(0, lambda: os.startfile(str(LOG_PATH))) if LOG_PATH.exists() else None,
            ),
            Menu.SEPARATOR,
            MenuItem(t("tray_menu_quit"), schedule(self._real_quit)),
        )

    def refresh_tray_menu(self):
        if not self.tray_icon:
            return
        try:
            self.tray_icon.menu = self._build_tray_menu()
            self.tray_icon.update_menu()
        except Exception:
            pass

    # ---- Window davranislari ------------------------------------------------
    def _on_close(self):
        """X butonu — tray'e gizle, ilk seferinde bilgi balonu goster."""
        logging.info("WM_DELETE_WINDOW fired — hiding window to tray.")
        cfg = load_config()
        first_time = not cfg.get("tray_minimize_notice_shown", False)

        self._hide_window_to_tray()

        # Tray icon yoksa fallback: kullaniciyi sasirtma, gercekten kapat
        if not self.tray_icon:
            logging.warning("No tray icon active — quitting app since "
                            "minimizing would hide the only UI.")
            self._real_quit()
            return

        if first_time:
            cfg["tray_minimize_notice_shown"] = True
            save_config(cfg)
            try:
                self.tray_icon.notify(
                    t("gui_minimized_message_first"),
                    t("gui_minimized_title"),
                )
            except Exception as e:
                logging.exception("tray.notify failed: %s", e)

    def _hide_window_to_tray(self):
        try:
            self.root.withdraw()
        except Exception:
            pass

    def _show_window(self):
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        except Exception:
            pass

    # ---- Catch-up + Usage Panel --------------------------------------------
    def _run_catch_up(self):
        """GUI start sonrası, scheduled saati geçip bugün çalışmamış görevleri tetikle."""
        cfg = load_config()
        if not cfg.get("enable_catch_up", True):
            return
        try:
            missed = find_missed_tasks()
        except Exception:
            logging.exception("find_missed_tasks failed")
            return
        if not missed:
            return
        logging.info("Catch-up: firing %d missed task(s): %s", len(missed), missed)

        def fire_all():
            for tid in missed:
                try:
                    run_task_by_id(tid)
                except Exception:
                    logging.exception("Catch-up run_task_by_id failed for %s", tid)

        threading.Thread(target=fire_all, daemon=True,
                         name="catch-up-runner").start()

    def _open_usage_panel(self):
        if getattr(self, "usage_panel", None) is not None:
            try:
                self.usage_panel.deiconify()
                self.usage_panel.lift()
                return
            except Exception:
                pass
        try:
            self.usage_panel = UsagePanel(self.root)
        except Exception:
            logging.exception("UsagePanel failed to open")
            self.usage_panel = None

    def _close_usage_panel(self):
        if getattr(self, "usage_panel", None) is not None:
            try:
                self.usage_panel.destroy()
            except Exception:
                pass
            self.usage_panel = None

    def _real_quit(self):
        if self._quitting:
            return
        self._quitting = True
        # Tray'i durdur
        try:
            if self.tray_icon:
                self.tray_icon.stop()
        except Exception:
            pass
        # Pencereyi kapat
        try:
            self.root.quit()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass


def run_gui(start_in_tray: bool = False, single_instance=None):
    """GUI'yi başlat.

    single_instance: SingleInstance objesi (opsiyonel). Verilirse, ikinci instance
    açıldığında SetEvent ile gelen "show window" sinyalini dinler ve pencereyi
    deiconify eder.
    """
    load_config()
    app = SchedulerApp(start_in_tray=start_in_tray)

    if single_instance is not None and getattr(single_instance, "is_first_instance", False):
        def _on_show_request():
            # Background thread → tkinter main thread
            try:
                app.root.after(0, app._show_window)
            except Exception:
                logging.exception("scheduling show window failed")

        try:
            single_instance.listen_show_requests(_on_show_request)
        except Exception:
            logging.exception("listen_show_requests setup failed")

    try:
        app.root.mainloop()
    finally:
        try:
            if app.tray_icon:
                app.tray_icon.stop()
        except Exception:
            pass


if __name__ == "__main__":
    run_gui()
