"""
Claude Scheduler - Çekirdek motor
=================================
Konfigürasyon, çoklu görev veri modeli, Claude CLI keşfi, Windows Görev
Zamanlayıcı entegrasyonu ve Claude oturumu çalıştırma mantığı burada.

CLI giriş noktaları (production'da windowed exe — kullanıcı normalde GUI'yi
kullanır, bu komutlar daha çok scheduled task / installer içindir):
    claude_scheduler.exe                  -> argümansız çalıştırılırsa GUI'yi açar
    claude_scheduler.exe gui              -> GUI penceresi
    claude_scheduler.exe tray             -> tray ikonu
    claude_scheduler.exe run              -> tüm açık görevleri sırayla çalıştırır (legacy)
    claude_scheduler.exe run-task <id>    -> belirli bir görevi çalıştırır
    claude_scheduler.exe install-tray     -> tray autostart (logon trigger) görevi kur
    claude_scheduler.exe uninstall-tray   -> tray autostart görevini sil
    claude_scheduler.exe migrate          -> eski tek-görev config'ini yeni şemaya taşır
"""

import sys
import os
import json
import shutil
import subprocess
import logging
import tempfile
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional

from i18n import t, set_lang, get_lang


# stdout/stderr UTF-8 (PyInstaller --windowed'da bunlar None olabilir, try)
for _stream in (sys.stdout, sys.stderr):
    try:
        if _stream is not None:
            _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


# ---- Sabitler ---------------------------------------------------------------
APP_NAME = "ClaudeScheduler"
TRAY_TASK_NAME = "ClaudeSchedulerTray"
TASK_PREFIX = "ClaudeSched_"  # her oturum görevi: ClaudeSched_<id>
LEGACY_TASK_NAME = "ClaudeCodeDailySession"  # eski single-task adı
LEGACY_TRAY_TASK = "ClaudeCodeSchedulerTray"

APPDATA = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
CONFIG_PATH = APPDATA / "config.json"
LOG_PATH = APPDATA / "scheduler.log"

DEFAULT_CONFIG = {
    "language": "en",
    "wake_computer": True,
    "claude_command": "",
    "appearance_mode": "dark",          # "dark" | "light" | "system"
    "color_theme": "blue",               # customtkinter renk teması
    "auth_verified": False,              # son test'te login OK mu
    "tray_minimize_notice_shown": False, # X'e ilk basınca bildirim gösterildi mi
    "skip_if_active_session": True,      # Claude son N saatte kullanıldıysa task'ı atla
    "active_lookback_hours": 4,          # "aktif" sayma penceresi
    "enable_catch_up": True,             # GUI açılışında kaçırılmış görevleri tetikle
    "show_usage_panel": False,           # Mini sağ alt köşe paneli göster
    "tasks": [],                         # çoklu görev listesi
}

DEFAULT_TASK = {
    "id": "",
    "name": "New task",
    "time": "16:00",
    "message": "hello",
    "enabled": True,
    "mode": "cli",       # "cli" → claude -p, "desktop" → UI automation
    "new_chat": True,    # only used when mode=desktop
    # ---- Schedule ----
    "schedule_type": "daily",  # "daily" | "weekly" | "monthly" | "yearly"
    "days_of_week": [0, 1, 2, 3, 4, 5, 6],  # Mon=0..Sun=6 (only for weekly)
    "day_of_month": 1,         # 1-31 (monthly/yearly)
    "month_of_year": 1,        # 1-12 (yearly)
    # ---- Run tracking ----
    "last_run_at": "",         # ISO datetime, son başarılı çalışma
    "last_run_outcome": "",    # "ok" | "skipped_active" | "not_logged_in" | "error"
}


# ---- Schedule block builders -----------------------------------------------
_WEEKDAY_NAMES = [
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday",
]
_MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _build_schedule_block(task: dict, start_iso: str) -> str:
    """Görevin schedule_type'ına göre <CalendarTrigger> bloğu üretir."""
    schedule_type = task.get("schedule_type", "daily")

    if schedule_type == "weekly":
        days = task.get("days_of_week", [0, 1, 2, 3, 4, 5, 6])
        if not days:
            days = [0, 1, 2, 3, 4, 5, 6]  # safety: en az 1 gün
        days_xml = "".join(f"<{_WEEKDAY_NAMES[d]} />" for d in sorted(set(days))
                           if 0 <= d <= 6)
        return f"""<CalendarTrigger>
      <StartBoundary>{start_iso}</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByWeek>
        <DaysOfWeek>{days_xml}</DaysOfWeek>
        <WeeksInterval>1</WeeksInterval>
      </ScheduleByWeek>
    </CalendarTrigger>"""

    if schedule_type == "monthly":
        day = max(1, min(31, int(task.get("day_of_month", 1))))
        all_months = "".join(f"<{m} />" for m in _MONTH_NAMES)
        return f"""<CalendarTrigger>
      <StartBoundary>{start_iso}</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByMonth>
        <DaysOfMonth><Day>{day}</Day></DaysOfMonth>
        <Months>{all_months}</Months>
      </ScheduleByMonth>
    </CalendarTrigger>"""

    if schedule_type == "yearly":
        day = max(1, min(31, int(task.get("day_of_month", 1))))
        month = max(1, min(12, int(task.get("month_of_year", 1))))
        return f"""<CalendarTrigger>
      <StartBoundary>{start_iso}</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByMonth>
        <DaysOfMonth><Day>{day}</Day></DaysOfMonth>
        <Months><{_MONTH_NAMES[month - 1]} /></Months>
      </ScheduleByMonth>
    </CalendarTrigger>"""

    # daily (default)
    return f"""<CalendarTrigger>
      <StartBoundary>{start_iso}</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
    </CalendarTrigger>"""


# ---- Logging ---------------------------------------------------------------
def setup_logging():
    APPDATA.mkdir(parents=True, exist_ok=True)
    if not logging.getLogger().handlers:
        logging.basicConfig(
            filename=str(LOG_PATH),
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s",
            encoding="utf-8",
        )


# ---- Config IO --------------------------------------------------------------
def load_config() -> dict:
    APPDATA.mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.exists():
        cfg = DEFAULT_CONFIG.copy()
        cfg["tasks"] = []
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        set_lang(cfg.get("language", "en"))
        return cfg

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)

    cfg = DEFAULT_CONFIG.copy()
    cfg.update(raw)

    # Migration: eski şema (time/message üst seviyede) → tasks listesi
    if "tasks" not in raw:
        cfg["tasks"] = []
        legacy_time = raw.get("time")
        legacy_msg = raw.get("message")
        if legacy_time and legacy_msg:
            cfg["tasks"].append({
                "id": uuid.uuid4().hex[:8],
                "name": "Daily session",
                "time": legacy_time,
                "message": legacy_msg,
                "enabled": True,
            })
        # Eski alanları temizle
        for k in ("time", "message"):
            cfg.pop(k, None)
        save_config(cfg)

    if not isinstance(cfg.get("tasks"), list):
        cfg["tasks"] = []

    set_lang(cfg.get("language", "en"))
    return cfg


def save_config(cfg: dict):
    APPDATA.mkdir(parents=True, exist_ok=True)
    # Üst seviye legacy alanları yazma
    cfg.pop("time", None)
    cfg.pop("message", None)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


# ---- Yardımcılar ------------------------------------------------------------
def get_executable_path() -> str:
    if getattr(sys, "frozen", False):
        return sys.executable
    return f'{sys.executable}" "{os.path.abspath(__file__)}'


def validate_time(time_str: str) -> bool:
    try:
        datetime.strptime(time_str, "%H:%M")
        return True
    except ValueError:
        return False


def new_task_id() -> str:
    return uuid.uuid4().hex[:8]


def task_scheduler_name(task_id: str) -> str:
    return TASK_PREFIX + task_id


# ---- Aktif Claude oturumu tespiti -----------------------------------------
def is_claude_recently_active(within_hours: float = 4.0) -> tuple[bool, Optional[float]]:
    """%APPDATA%\\Claude altındaki session/storage dosyalarını tarar; son
    `within_hours` içinde değişen herhangi bir dosya varsa Claude aktif sayar.

    Returns: (is_active, latest_mtime) — latest_mtime epoch saniye veya None.
    """
    import time

    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        return False, None
    base = Path(appdata) / "Claude"
    if not base.is_dir():
        return False, None

    cutoff = time.time() - (within_hours * 3600.0)
    latest = None
    # Sadece kullanıcı aktivitesi yansıtması beklenen yerler — log dosyaları
    # değil, gerçek session içerikleri:
    candidates = [
        base / "claude-code-sessions",
        base / "Local Storage",
        base / "Session Storage",
        base / "IndexedDB",
        base / "Local Agent Mode Sessions",
        base / "local-agent-mode-sessions",
    ]
    for c in candidates:
        if not c.is_dir():
            continue
        try:
            for p in c.rglob("*"):
                try:
                    if not p.is_file():
                        continue
                    mt = p.stat().st_mtime
                    if mt > cutoff:
                        if latest is None or mt > latest:
                            latest = mt
                except (OSError, PermissionError):
                    continue
        except (OSError, PermissionError):
            continue
    return (latest is not None), latest


def estimate_session_reset_seconds(latest_mtime: Optional[float],
                                    window_hours: float = 5.0) -> Optional[float]:
    """En son aktivitenin üzerinden 5 saat geçince yeni window açılır varsayımıyla
    şu an itibarıyla kalan saniyeyi döner. Aktivite yoksa None."""
    import time
    if latest_mtime is None:
        return None
    elapsed = time.time() - latest_mtime
    remaining = (window_hours * 3600.0) - elapsed
    return max(0.0, remaining)


# ---- Claude CLI keşfi -------------------------------------------------------
def find_claude_command(configured: str = "") -> Optional[str]:
    if configured and configured not in ("claude", ""):
        if Path(configured).exists():
            return configured

    for name in ("claude", "claude.cmd", "claude.exe"):
        found = shutil.which(name)
        if found:
            return found

    appdata = os.environ.get("APPDATA", "")
    localappdata = os.environ.get("LOCALAPPDATA", "")
    home = Path.home()

    if appdata:
        native_root = Path(appdata) / "Claude" / "claude-code"
        if native_root.is_dir():
            version_dirs = [d for d in native_root.iterdir() if d.is_dir()]
            if version_dirs:
                def _vkey(p: Path):
                    try:
                        return tuple(int(x) for x in p.name.split("."))
                    except ValueError:
                        return ()
                try:
                    latest = max(version_dirs, key=lambda p: (_vkey(p), p.stat().st_mtime))
                except Exception:
                    latest = max(version_dirs, key=lambda p: p.stat().st_mtime)
                exe = latest / "claude.exe"
                if exe.exists():
                    return str(exe)

    candidates = []
    if appdata:
        candidates += [
            Path(appdata) / "npm" / "claude.cmd",
            Path(appdata) / "npm" / "claude.ps1",
        ]
    if localappdata:
        candidates += [
            Path(localappdata) / "Programs" / "claude" / "claude.exe",
        ]
    candidates += [
        home / "AppData" / "Roaming" / "npm" / "claude.cmd",
        home / ".bun" / "bin" / "claude.exe",
        home / ".local" / "bin" / "claude.exe",
        Path("C:/Program Files/nodejs/claude.cmd"),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return None


# ---- Claude oturumu çalıştır ------------------------------------------------
def run_claude_message(message: str, claude_cmd: str, timeout: int = 120) -> dict:
    """Claude'a tek bir mesaj gönderir. Sonucu dict olarak döner.
    Çağıran taraf log'lama yapar.

    returns: {ok, returncode, stdout, stderr, error, not_logged_in}
    """
    CREATE_NO_WINDOW = 0x08000000
    res = {
        "ok": False, "returncode": None, "stdout": "", "stderr": "",
        "error": None, "not_logged_in": False,
    }
    try:
        p = subprocess.run(
            [claude_cmd, "-p", message],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        res["returncode"] = p.returncode
        res["stdout"] = p.stdout or ""
        res["stderr"] = p.stderr or ""
        combined = (res["stdout"] + res["stderr"]).lower()
        if "not logged in" in combined:
            res["not_logged_in"] = True
        res["ok"] = (p.returncode == 0) and not res["not_logged_in"]
    except subprocess.TimeoutExpired:
        res["error"] = "timeout"
    except Exception as e:
        res["error"] = str(e)
    return res


def _update_task_run_record(task_id: str, outcome: str):
    """task'ın last_run_at/last_run_outcome alanlarını güncelle ve config'i kaydet."""
    cfg = load_config()
    tasks = cfg.get("tasks", [])
    now_iso = datetime.now().isoformat(timespec="seconds")
    for i, t_ in enumerate(tasks):
        if t_.get("id") == task_id:
            t_["last_run_at"] = now_iso
            t_["last_run_outcome"] = outcome
            tasks[i] = t_
            break
    cfg["tasks"] = tasks
    save_config(cfg)


def run_task_by_id(task_id: str) -> int:
    """Bir görevin mesajını Claude'a gönder; returncode benzeri int dön.
    Task'in 'mode' alanına göre CLI veya Desktop UI automation kullanır.
    skip_if_active_session=True iken Claude son N saatte aktifse atlar."""
    setup_logging()
    cfg = load_config()

    task = next((t_ for t_ in cfg.get("tasks", []) if t_.get("id") == task_id), None)
    if not task:
        logging.error("Task not found: %s", task_id)
        return 1
    if not task.get("enabled", True):
        logging.info("Task '%s' (%s) is disabled — skipping.", task.get("name"), task_id)
        return 0

    # Skip if active Claude session
    if cfg.get("skip_if_active_session", True):
        lookback = float(cfg.get("active_lookback_hours", 4))
        active, latest = is_claude_recently_active(within_hours=lookback)
        if active:
            from datetime import datetime as _dt
            last_str = ""
            if latest:
                last_str = _dt.fromtimestamp(latest).strftime("%Y-%m-%d %H:%M:%S")
            logging.info(
                "[task=%s name=%r] Skipping — Claude active recently (last activity: %s, lookback %sh)",
                task_id, task.get("name"), last_str, lookback,
            )
            _update_task_run_record(task_id, "skipped_active")
            return 0

    mode = task.get("mode", "cli")
    message = task.get("message", "")

    # ---- UI Automation path ----
    if mode == "desktop":
        try:
            from ui_automation import (
                send_message_to_desktop, is_available, is_claude_desktop_running,
            )
        except Exception as e:
            logging.error("[task=%s mode=desktop] UI automation module unavailable: %s",
                          task_id, e)
            return 1
        if not is_available():
            logging.error(
                "[task=%s mode=desktop] pyautogui/pygetwindow/pyperclip missing. "
                "Install: pip install pyautogui pygetwindow pyperclip", task_id,
            )
            return 1
        if not is_claude_desktop_running():
            logging.error(
                "[task=%s mode=desktop] Claude Desktop is not running. "
                "Open Claude Desktop first.", task_id,
            )
            return 1
        logging.info(
            "[task=%s name=%r mode=desktop] Sending via Desktop UI: %r",
            task_id, task.get("name"), message,
        )
        result = send_message_to_desktop(message, new_chat=task.get("new_chat", True))
        if result.get("ok"):
            logging.info("[task=%s mode=desktop] Message sent successfully.", task_id)
            _update_task_run_record(task_id, "ok")
            return 0
        logging.error("[task=%s mode=desktop] Failed: %s",
                      task_id, result.get("error"))
        _update_task_run_record(task_id, "error")
        return 1

    # ---- CLI path (default) ----
    claude_cmd = find_claude_command(cfg.get("claude_command", ""))
    if not claude_cmd:
        logging.error(t("claude_not_found_log"))
        return 1

    logging.info("[task=%s name=%r mode=cli] %s",
                 task_id, task.get("name"),
                 t("claude_starting") % (claude_cmd, message))
    result = run_claude_message(message, claude_cmd)

    logging.info("[task=%s] " + t("claude_exit_code"), task_id, result["returncode"])
    if result["stdout"]:
        logging.info("[task=%s] " + t("claude_stdout"), task_id, result["stdout"][:500])
    if result["stderr"]:
        logging.warning("[task=%s] " + t("claude_stderr"), task_id, result["stderr"][:500])
    if result["error"] == "timeout":
        logging.error("[task=%s] " + t("claude_timeout"), task_id)
    elif result["error"]:
        logging.error("[task=%s] %s", task_id, result["error"])
    if result["not_logged_in"]:
        logging.error("[task=%s] " + t("claude_not_logged_in"), task_id)
        cfg["auth_verified"] = False
        save_config(cfg)
        _update_task_run_record(task_id, "not_logged_in")
        return 1
    if result["ok"]:
        cfg["auth_verified"] = True
        save_config(cfg)
        _update_task_run_record(task_id, "ok")
        return 0
    _update_task_run_record(task_id, "error")
    return 1 if result["returncode"] is None else int(result["returncode"])


# ---- Claude account info detection ----------------------------------------
def find_claude_account_info() -> dict:
    """%APPDATA%\\Claude altındaki dosyalardan hesap email'ini tespite çalışır.
    Bulamazsa boş dict. Sadece görüntü amaçlı; auth ile ilgisi yok."""
    info = {"email": None, "source": None}
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        return info
    base = Path(appdata) / "Claude"
    if not base.is_dir():
        return info

    # 1) config.json içinde email/email-benzeri alan ara
    config_path = base / "config.json"
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for key in ("email", "userEmail", "user_email", "account_email"):
                if isinstance(data.get(key), str):
                    info["email"] = data[key]
                    info["source"] = "config.json"
                    return info
            user_obj = data.get("user")
            if isinstance(user_obj, dict):
                em = user_obj.get("email")
                if isinstance(em, str):
                    info["email"] = em
                    info["source"] = "config.json:user"
                    return info
            account_obj = data.get("account")
            if isinstance(account_obj, dict):
                em = account_obj.get("email")
                if isinstance(em, str):
                    info["email"] = em
                    info["source"] = "config.json:account"
                    return info
        except Exception:
            pass

    # 2) Diger plausible config dosyalarini grep et (.json)
    try:
        import re
        email_re = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
        for p in base.glob("*.json"):
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
                m = email_re.search(txt)
                if m:
                    info["email"] = m.group(0)
                    info["source"] = p.name
                    return info
            except Exception:
                continue
    except Exception:
        pass
    return info


def find_missed_tasks() -> list[str]:
    """GUI başlangıcında: bugünkü scheduled saati geçmiş ama bugün hiç çalışmamış
    görevlerin id listesini döner. Sadece daily/weekly desteklenir; monthly/yearly
    için Windows scheduled task zaten StartWhenAvailable ile catch-up yapar.

    'Bugün çalıştı mı?' kontrolü: last_run_at bugünkü scheduled saatten sonra mı?
    """
    cfg = load_config()
    if not cfg.get("enable_catch_up", True):
        return []

    now = datetime.now()
    today = now.date()
    weekday = now.weekday()  # Mon=0..Sun=6
    missed: list[str] = []

    for task in cfg.get("tasks", []):
        if not task.get("enabled", True):
            continue
        schedule_type = task.get("schedule_type", "daily")
        if schedule_type not in ("daily", "weekly"):
            continue  # monthly/yearly için Windows kendisi yeterli

        if schedule_type == "weekly":
            allowed_days = task.get("days_of_week", [0, 1, 2, 3, 4, 5, 6])
            if weekday not in allowed_days:
                continue

        time_str = task.get("time", "16:00")
        try:
            hh, mm = map(int, time_str.split(":"))
        except (ValueError, TypeError):
            continue
        scheduled_today = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if now < scheduled_today:
            continue  # saat henüz gelmedi

        # last_run_at bugün scheduled saatten sonra mı?
        last_run = task.get("last_run_at", "")
        already_ran_today = False
        if last_run:
            try:
                last_dt = datetime.fromisoformat(last_run)
                if last_dt >= scheduled_today:
                    already_ran_today = True
            except ValueError:
                pass
        if not already_ran_today:
            missed.append(task["id"])
    return missed


def run_all_open_tasks() -> int:
    """Argümansız 'run' veya legacy single-task fallback için tüm açık görevleri çalıştırır."""
    setup_logging()
    cfg = load_config()
    tasks = [tk for tk in cfg.get("tasks", []) if tk.get("enabled", True)]
    if not tasks:
        logging.info("No tasks configured.")
        return 0
    rc = 0
    for tk in tasks:
        try:
            r = run_task_by_id(tk["id"])
            rc = rc or r
        except Exception as e:
            logging.exception("Task %s failed: %s", tk.get("id"), e)
            rc = 1
    return rc


# ---- Windows scheduled task XML --------------------------------------------
def _build_task_xml(task: dict, exe_path: str, args: str, wake: bool, description: str) -> str:
    """Tüm task XML'ini üretir; schedule block'u task'in türüne göre değişir."""
    time_str = task.get("time", "16:00")
    now = datetime.now()
    hour, minute = map(int, time_str.split(":"))
    start = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    start_iso = start.strftime("%Y-%m-%dT%H:%M:%S")
    command_arg = f'"{exe_path}"'
    wake_xml = "<WakeToRun>true</WakeToRun>" if wake else "<WakeToRun>false</WakeToRun>"
    schedule_block = _build_schedule_block(task, start_iso)
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>{description}</Description>
  </RegistrationInfo>
  <Triggers>
    {schedule_block}
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings>
      <StopOnIdleEnd>false</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    {wake_xml}
    <ExecutionTimeLimit>PT10M</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{command_arg}</Command>
      <Arguments>{args}</Arguments>
    </Exec>
  </Actions>
</Task>
"""


def _build_logon_task_xml(exe_path: str, description: str) -> str:
    command_arg = f'"{exe_path}"'
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>{description}</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{command_arg}</Command>
      <Arguments>tray</Arguments>
    </Exec>
  </Actions>
</Task>
"""


def _register_xml_task(task_name: str, xml: str) -> bool:
    if sys.platform != "win32":
        return False
    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".xml", delete=False, encoding="utf-16"
    )
    try:
        tmp.write(xml)
        tmp.close()
        cmd = ["schtasks", "/Create", "/TN", task_name, "/XML", tmp.name, "/F"]
        CREATE_NO_WINDOW = 0x08000000
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            creationflags=CREATE_NO_WINDOW,
        )
        return result.returncode == 0
    finally:
        try:
            os.unlink(tmp.name)
        except Exception:
            pass


def _delete_scheduled_task(task_name: str) -> bool:
    if sys.platform != "win32":
        return False
    CREATE_NO_WINDOW = 0x08000000
    r = subprocess.run(
        ["schtasks", "/Delete", "/TN", task_name, "/F"],
        capture_output=True, text=True,
        encoding="utf-8", errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    return r.returncode == 0


def is_scheduled_task_registered(task_name: str) -> bool:
    if sys.platform != "win32":
        return False
    CREATE_NO_WINDOW = 0x08000000
    r = subprocess.run(
        ["schtasks", "/Query", "/TN", task_name],
        capture_output=True, text=True,
        encoding="utf-8", errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    return r.returncode == 0


# ---- Görev (task) seviyesi API'leri ----------------------------------------
def register_app_task(task: dict) -> bool:
    """App task'ini Windows scheduled task'e kaydet (schedule_type'a göre)."""
    cfg = load_config()
    exe = get_executable_path()
    desc = f"Claude Scheduler — {task.get('name', '')}"
    args = f"run-task {task['id']}"
    xml = _build_task_xml(
        task, exe, args,
        cfg.get("wake_computer", True),
        desc,
    )
    return _register_xml_task(task_scheduler_name(task["id"]), xml)


def unregister_app_task(task_id: str) -> bool:
    return _delete_scheduled_task(task_scheduler_name(task_id))


RUN_REGISTRY_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_REGISTRY_NAME = "ClaudeScheduler"


def _registry_autostart_get():
    """Registry'deki Run entry'sinin mevcut value'sunu (varsa) döner."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REGISTRY_KEY, 0,
                            winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, RUN_REGISTRY_NAME)
            return value
    except FileNotFoundError:
        return None
    except OSError:
        return None


def _registry_autostart_set() -> bool:
    """HKCU\\...\\Run altına ClaudeScheduler değerini ekler/günceller.
    Bu ekleme Settings → Startup Apps'te ve Task Manager → Startup tab'ında
    görünür hale getirir."""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        exe = get_executable_path()
        # Tray modunda baslat. Yol bosluk icerebilir, tirnak iceren komut yaz.
        cmd_value = f'"{exe}" tray'
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REGISTRY_KEY, 0,
                            winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, RUN_REGISTRY_NAME, 0, winreg.REG_SZ, cmd_value)
        return True
    except Exception:
        return False


def _registry_autostart_remove() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REGISTRY_KEY, 0,
                            winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, RUN_REGISTRY_NAME)
        return True
    except FileNotFoundError:
        return True
    except OSError as e:
        # ERROR_FILE_NOT_FOUND
        if getattr(e, "winerror", None) == 2:
            return True
        return False


def is_tray_autostart_enabled() -> bool:
    """Registry'de veya eski scheduled task'ta — herhangi birinde varsa True."""
    if _registry_autostart_get():
        return True
    if is_scheduled_task_registered(TRAY_TASK_NAME):
        return True
    return False


def install_tray_logon() -> bool:
    """Tray autostart'i kur. Yeni yontem: registry HKCU\\...\\Run.
    Eski scheduled task TRAY_TASK_NAME varsa ona migrate eder (sil)."""
    # Eski scheduled task'i temizle (artik registry kullaniyoruz)
    try:
        if is_scheduled_task_registered(TRAY_TASK_NAME):
            _delete_scheduled_task(TRAY_TASK_NAME)
    except Exception:
        pass
    return _registry_autostart_set()


def uninstall_tray_logon() -> bool:
    """Hem registry'i hem eski scheduled task'i temizle."""
    ok = _registry_autostart_remove()
    try:
        if is_scheduled_task_registered(TRAY_TASK_NAME):
            _delete_scheduled_task(TRAY_TASK_NAME)
    except Exception:
        pass
    return ok


def cleanup_legacy_tasks():
    """Eski tek-görev ve eski tray task adlarını temizler."""
    for old_name in (LEGACY_TASK_NAME, LEGACY_TRAY_TASK):
        if is_scheduled_task_registered(old_name):
            _delete_scheduled_task(old_name)


# ---- CLI komutları (installer / scheduled task içindir) ---------------------
def cmd_install_tray():
    return 0 if install_tray_logon() else 1


def cmd_uninstall_tray():
    return 0 if uninstall_tray_logon() else 1


def cmd_run_task(task_id: str):
    return run_task_by_id(task_id)


def cmd_run_all():
    return run_all_open_tasks()


def cmd_migrate():
    """Eski şemayı yeni şemaya geçir; eski Windows görevini de temizle."""
    setup_logging()
    cleanup_legacy_tasks()
    cfg = load_config()  # load zaten migration yapıyor
    save_config(cfg)
    logging.info("Migration done. Tasks: %d", len(cfg.get("tasks", [])))
    return 0


def _launch_gui(start_in_tray: bool = False):
    """GUI'yi (gerekirse tray modunda) tek-instance kontrolüyle başlat.
    Eğer zaten çalışan bir instance varsa onun penceresini göstermeye sinyal
    gönder ve hemen çık."""
    setup_logging()
    try:
        from single_instance import SingleInstance
    except Exception:
        SingleInstance = None  # type: ignore

    si = None
    if SingleInstance is not None and sys.platform == "win32":
        si = SingleInstance()
        if not si.acquire():
            # Bir başka instance zaten çalışıyor — pencereyi göstermesi için sinyal at
            logging.info("Another instance running — signalling show-window and exiting.")
            try:
                SingleInstance.signal_show_window()
            except Exception:
                logging.exception("signal_show_window failed")
            return 0

    try:
        from claude_gui import run_gui
        run_gui(start_in_tray=start_in_tray, single_instance=si)
        return 0
    except Exception:
        logging.exception("GUI failed to launch")
        return 1
    finally:
        if si is not None:
            try:
                si.release()
            except Exception:
                pass


# ---- Giriş noktası ----------------------------------------------------------
def main():
    load_config()  # set_lang yapar

    args = sys.argv[1:]

    if not args:
        # Argümansız: GUI'yi aç (eski davranış 'run' idi; scheduled task artık
        # 'run-task <id>' ile çağrılıyor, dolayısıyla argümansız=GUI güvenli)
        return _launch_gui()

    command = args[0].lower()

    if command == "gui":
        return _launch_gui(start_in_tray=False)
    if command == "tray":
        # Logon trigger bunu çağırır → GUI'yi tray modda başlat (window gizli)
        return _launch_gui(start_in_tray=True)
    if command == "run":
        return cmd_run_all()
    if command == "run-task":
        if len(args) < 2:
            return 1
        return cmd_run_task(args[1])
    if command == "install-tray":
        return cmd_install_tray()
    if command == "uninstall-tray":
        return cmd_uninstall_tray()
    if command == "migrate":
        return cmd_migrate()
    if command == "version":
        try:
            sys.stdout.write("Claude Scheduler 2.0.0\n")
        except Exception:
            pass
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
