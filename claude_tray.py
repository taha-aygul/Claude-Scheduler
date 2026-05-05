"""
Claude Scheduler - Tray shim (deprecated)
=========================================
v2.0'da tray, GUI ile aynı süreçte çalışıyor (claude_gui.py içinde). Bu modül
sadece geriye dönük uyumluluk için tutuluyor — eski tray autostart görevi
``claude_scheduler.exe tray`` komutunu çağırırsa o doğrudan
``claude_scheduler.main()`` üzerinden ``_launch_gui(start_in_tray=True)`` ile
yönlendirilir; bu modüle ihtiyaç kalmaz.
"""

from claude_gui import run_gui


def run_tray():
    run_gui(start_in_tray=True)


if __name__ == "__main__":
    run_tray()
