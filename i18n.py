"""
Basit iki dilli (TR/EN) i18n katmanı.
Uygulama başlarken ``set_lang(cfg.get("language", "en"))`` çağrılır.
String'ler ``t("key", *args)`` ile alınır; bilinmeyen anahtar verildiğinde
İngilizce sözlük fallback olur, o da yoksa anahtarın kendisi döner.
"""

TRANSLATIONS = {
    "en": {
        # ---- Logging / cmd_run ----
        "claude_starting": "Starting Claude session (cmd=%s, msg=%r)",
        "claude_not_found_log": (
            "Claude CLI not found. Set the full path in 'claude_command' field "
            "of config.json. Searched: PATH, "
            "%%APPDATA%%\\Claude\\claude-code\\<version>, %%APPDATA%%\\npm, "
            "%%LOCALAPPDATA%%\\Programs\\claude, ~\\.bun\\bin, ~\\.local\\bin"
        ),
        "claude_exit_code": "Claude exit code: %s",
        "claude_stdout": "STDOUT: %s",
        "claude_stderr": "STDERR: %s",
        "claude_timeout": "Claude command timed out (120s).",
        "claude_unexpected_error": "Unexpected error: %s",
        "claude_not_logged_in": (
            "Claude is not authenticated. Open a terminal, run 'claude' once "
            "and complete the browser login. After that the scheduled task "
            "will work without prompting."
        ),

        # ---- cmd_install ----
        "install_invalid_time": "Invalid time format: %r. Expected HH:MM (e.g. 16:00).",
        "install_claude_missing": (
            "Claude CLI was not found. Install Claude Code first or set "
            "'claude_command' in %s."
        ),
        "install_creating_task": "Creating daily task '%s' to run at %s...",
        "install_success": "Done. Task will run daily at %s.",
        "install_failure": "Could not register task. Check the log for details.",

        # ---- cmd_uninstall ----
        "uninstall_removing": "Removing task '%s'...",
        "uninstall_success": "Removed.",
        "uninstall_not_found": "Task was not registered, nothing to do.",

        # ---- tray task install/uninstall ----
        "install_tray_creating": "Registering tray app to start at logon...",
        "install_tray_success": "Tray will start at next logon.",
        "uninstall_tray_removing": "Removing tray autostart task...",
        "uninstall_tray_success": "Tray autostart task removed.",

        # ---- cmd_status ----
        "status_header": "=== Claude Scheduler status ===",
        "status_time": "Time            : %s",
        "status_message": "Message         : %s",
        "status_language": "Language        : %s",
        "status_claude": "Claude CLI      : %s",
        "status_config_file": "Config file     : %s",
        "status_log_file": "Log file        : %s",
        "status_executable": "Executable      : %s",
        "status_tasks_header": "Scheduled tasks:",
        "status_task_daily": "Daily session",
        "status_task_tray": "Tray autostart",
        "status_registered": "registered",
        "status_not_registered": "NOT registered",
        "status_not_found": "NOT FOUND",

        # ---- cmd_find_claude ----
        "find_claude_found": "Found: %s",
        "find_claude_not_found": "Claude CLI not found.",
        "find_claude_hint": "  Set the full path in 'claude_command' field of: %s",

        # ---- usage / errors ----
        "unknown_command": "Unknown command: %s",

        # ---- Tray ----
        "tray_title": "Claude Scheduler",
        "tray_label_time": "Time: %s",
        "tray_label_task_registered": "Task: registered",
        "tray_label_task_missing": "Task: not registered",
        "tray_menu_run_now": "Run now (test)",
        "tray_menu_status": "Show status notification",
        "tray_menu_install_daily": "Install daily task",
        "tray_menu_uninstall_daily": "Remove daily task",
        "tray_menu_login": "Log in to Claude (interactive)",
        "tray_menu_open_config": "Open config file",
        "tray_menu_open_log": "Open log file",
        "tray_menu_quit": "Quit",
        "tray_running_title": "Running",
        "tray_running_msg": "Sending %r to Claude...",
        "tray_done_title": "Done",
        "tray_done_msg": "Finished. See log for details.",
        "tray_login_failed_title": "Claude not found",
        "tray_login_failed_msg": "Set 'claude_command' in config.json.",
        "tray_login_started_title": "Login started",
        "tray_login_started_msg": (
            "A terminal opened with Claude. Complete the browser login, then "
            "close the terminal."
        ),
        "tray_installed_title": "Installed",
        "tray_installed_msg": "Daily session will run at %s.",
        "tray_install_failed_title": "Error",
        "tray_install_failed_msg": "Could not register task. Check the log.",
        "tray_removed_title": "Removed",
        "tray_removed_msg": "Daily session task removed.",
        "tray_status_lines": (
            "Time: %(time)s\n"
            "Message: %(message)s\n"
            "Claude: %(claude)s\n"
            "Daily task: %(daily)s\n"
            "Tray autostart: %(tray)s"
        ),
        "tray_value_yes": "yes",
        "tray_value_no": "no",
        "tray_menu_open_window": "Open window",

        # ---- GUI ----
        "gui_window_title": "Claude Scheduler",
        "gui_tab_dashboard": "Dashboard",
        "gui_tab_settings": "Settings",
        "gui_tab_log": "Log",

        "gui_section_status": "Status",
        "gui_section_actions": "Actions",
        "gui_section_settings": "Configuration",

        "gui_status_time": "Schedule time",
        "gui_status_message": "Message",
        "gui_status_language": "Language",
        "gui_status_claude": "Claude CLI",
        "gui_status_daily": "Daily task",
        "gui_status_tray": "Tray autostart",

        "gui_btn_run_now": "Run now (test)",
        "gui_btn_login": "Log in to Claude",
        "gui_btn_refresh": "Refresh",
        "gui_btn_install_daily": "Install daily task",
        "gui_btn_uninstall_daily": "Remove daily task",
        "gui_btn_install_tray": "Install tray autostart",
        "gui_btn_uninstall_tray": "Remove tray autostart",
        "gui_btn_save_settings": "Save settings",
        "gui_btn_clear_log": "Clear log",
        "gui_btn_open_log_file": "Open log in editor",

        "gui_settings_time": "Schedule time (HH:MM):",
        "gui_settings_message": "Message to send:",
        "gui_settings_language": "Language:",
        "gui_settings_wake": "Wake the computer if it is asleep",
        "gui_settings_help": (
            "These values are stored in config.json. After changing the time, "
            "click 'Save settings' — if the daily task is already installed, "
            "you will be asked whether to re-register it with the new time."
        ),

        "gui_log_autoscroll": "Auto-scroll to newest entry",

        "gui_dialog_error": "Error",
        "gui_dialog_info": "Information",
        "gui_dialog_confirm": "Confirm",

        "gui_msg_running": "Running test session...",
        "gui_msg_run_done": "Test finished. See the Log tab.",
        "gui_msg_login_started": "Claude opened in a new console — complete the browser login there.",
        "gui_msg_installing": "Working...",
        "gui_msg_done": "Done.",
        "gui_msg_settings_saved": "Settings saved.",
        "gui_msg_settings_saved_full": "Settings have been written to config.json.",
        "gui_msg_reinstall_after_save": (
            "The daily task is already registered. Do you want to re-register "
            "it with the new schedule time?"
        ),
        "gui_msg_confirm_uninstall_daily": "Remove the daily Claude task from Windows Task Scheduler?",
        "gui_msg_confirm_uninstall_tray": "Remove the tray autostart task?",
        "gui_msg_confirm_clear_log": "Clear the entire log file? This cannot be undone.",
        "gui_msg_login_help": (
            "If the test fails with 'Not logged in', click 'Log in to Claude' — "
            "it opens Claude in a new terminal where you complete the browser "
            "OAuth flow once."
        ),

        # ---- GUI v2 (multi-task, sidebar, settings) ----
        "gui_app_title": "Claude Scheduler",
        "gui_app_tagline": "Schedule daily Claude Code sessions",
        "gui_splash_loading": "Loading Claude Scheduler...",
        "gui_nav_tasks": "Tasks",
        "gui_nav_settings": "Settings",
        "gui_nav_logs": "Logs",
        "gui_nav_about": "About",

        "gui_auth_unknown": "Authentication state unknown — click Verify to test",
        "gui_auth_logged_in": "Logged in to Claude — ready to run tasks",
        "gui_auth_logged_out": "Not logged in to Claude — click 'Log in to Claude'",
        "gui_auth_verifying": "Verifying...",
        "gui_btn_verify_login": "Verify",
        "gui_btn_login_now": "Log in to Claude",

        "gui_tasks_title": "Scheduled tasks",
        "gui_tasks_subtitle": "Each task runs at its own time, sending its own message to Claude.",
        "gui_tasks_empty": "No tasks yet. Click '+ New task' to create one.",
        "gui_tasks_add": "+ New task",
        "gui_tasks_count": "%d task(s)",

        "gui_task_card_disabled": "(disabled)",
        "gui_task_card_run": "Run now",
        "gui_task_card_edit": "Edit",
        "gui_task_card_delete": "Delete",
        "gui_task_card_enable": "Enable",
        "gui_task_card_disable": "Disable",
        "gui_task_card_registered": "Scheduled in Windows",
        "gui_task_card_not_registered": "Not registered with Windows scheduler",

        "gui_task_dlg_new": "New task",
        "gui_task_dlg_edit": "Edit task",
        "gui_task_field_name": "Task name",
        "gui_task_field_name_hint": "A short label, e.g. 'Morning standup'",
        "gui_task_field_time": "Run time (HH:MM, 24h)",
        "gui_task_field_message": "Message to send",
        "gui_task_field_enabled": "Enabled",
        "gui_task_btn_save": "Save",
        "gui_task_btn_cancel": "Cancel",
        "gui_task_validation_name": "Please enter a task name.",
        "gui_task_validation_time": "Time must be in HH:MM format (e.g. 09:30).",
        "gui_task_validation_message": "Message cannot be empty.",
        "gui_task_confirm_delete": "Delete task '%s'? This also removes the Windows scheduled task.",

        "gui_settings_title": "Settings",
        "gui_settings_section_appearance": "Appearance",
        "gui_settings_section_behavior": "Behavior",
        "gui_settings_section_advanced": "Advanced",
        "gui_settings_appearance_mode": "Theme mode",
        "gui_settings_appearance_dark": "Dark",
        "gui_settings_appearance_light": "Light",
        "gui_settings_appearance_system": "Follow system",
        "gui_settings_color_theme": "Accent color",
        "gui_settings_lang": "Language",
        "gui_settings_wake_label": "Wake the computer if it is asleep when a task fires",
        "gui_settings_tray_autostart_label": "Start tray icon automatically at logon",
        "gui_settings_start_in_tray_label": "When opening the app, start minimized in tray",
        "gui_settings_claude_path_label": "Claude CLI path (leave empty for auto-detect)",
        "gui_settings_claude_path_browse": "Browse...",
        "gui_settings_save": "Save settings",
        "gui_settings_saved": "Settings saved.",
        "gui_settings_restart_hint": "Theme changes apply immediately. Other settings take effect on next launch.",

        "gui_logs_title": "Activity log",
        "gui_logs_subtitle": "Live updates from scheduler.log — task runs, errors, auth events.",
        "gui_logs_btn_clear": "Clear log",
        "gui_logs_btn_open_file": "Open in editor",
        "gui_logs_autoscroll": "Auto-scroll",
        "gui_logs_confirm_clear": "Clear the log file? This cannot be undone.",

        "gui_about_title": "About Claude Scheduler",
        "gui_about_version": "Version %s",
        "gui_about_description": (
            "An unofficial scheduler that runs daily Claude Code prompts on "
            "Windows. Configure as many tasks as you want — each fires at its "
            "own time and sends its own message."
        ),
        "gui_about_claude": "Claude CLI:",
        "gui_about_config": "Config file:",
        "gui_about_log": "Log file:",
        "gui_about_open_folder": "Open data folder",

        "gui_dialog_yes": "Yes",
        "gui_dialog_no": "No",
        "gui_dialog_ok": "OK",
        "gui_dialog_cancel": "Cancel",

        "gui_minimized_title": "Claude Scheduler",
        "gui_minimized_message": "App is still running in the system tray.",
        "gui_minimized_message_first": "Window closed but the app keeps running in the system tray. Right-click the tray icon and choose Quit to exit completely.",

        "gui_auth_verify_progress": "Verifying Claude session...",
        "gui_auth_btn_login_compact": "Log in",

        # Profile chip (top-right)
        "gui_profile_logged_in": "Logged in",
        "gui_profile_logged_out": "Not logged in",
        "gui_profile_verifying": "Verifying...",
        "gui_profile_unknown": "Unknown",
        "gui_profile_menu_open": "Open Claude profile (web)",
        "gui_profile_menu_verify": "Verify session",
        "gui_profile_menu_logout": "Log out (opens Claude CLI)",
        "gui_profile_menu_about_account": "About account",
        "gui_profile_logout_confirm_title": "Log out of Claude",
        "gui_profile_logout_confirm_msg": (
            "This will open a Claude terminal. Type /logout there, complete "
            "any prompt, then close the terminal. Continue?"
        ),

        # Task mode selector
        "gui_task_field_mode": "Send via",
        "gui_task_mode_cli": "Claude CLI (silent, fast)",
        "gui_task_mode_desktop": "Claude Desktop app (UI automation)",
        "gui_task_mode_help_cli": (
            "Sends a one-shot prompt via the claude CLI. Headless, no UI is "
            "shown. Best for daily background runs."
        ),
        "gui_task_mode_help_desktop": (
            "Drives the Claude Desktop app via UI automation: focuses its "
            "window, opens a new chat, types your message and hits Enter. "
            "Use this if you want the message to count against your Desktop "
            "session window. Requires Claude Desktop to be running."
        ),
        "gui_task_field_new_chat": "Start a new chat (recommended)",
        "gui_task_mode_unavailable": (
            "UI automation libraries not installed. Reinstall the app or run: "
            "pip install pyautogui pygetwindow pyperclip"
        ),
        "gui_task_desktop_not_running": (
            "Claude Desktop isn't running right now. The task will fail at "
            "trigger time unless Claude Desktop is open."
        ),

        # Schedule
        "gui_task_field_schedule": "Schedule",
        "gui_task_schedule_daily": "Daily",
        "gui_task_schedule_weekly": "Weekly",
        "gui_task_schedule_monthly": "Monthly",
        "gui_task_schedule_yearly": "Yearly",
        "gui_task_field_days": "Days",
        "gui_task_preset_weekdays": "Weekdays",
        "gui_task_preset_weekend": "Weekend",
        "gui_task_preset_everyday": "Every day",
        "gui_task_field_day_of_month": "Day of month",
        "gui_task_field_month": "Month",
        "gui_task_field_day": "Day",
        "gui_task_validation_days": "Pick at least one day of the week.",
        "gui_task_validation_day_of_month": "Day must be between 1 and 31.",
        # 2-letter day abbreviations (Mon..Sun)
        "gui_day_mon": "Mo",
        "gui_day_tue": "Tu",
        "gui_day_wed": "We",
        "gui_day_thu": "Th",
        "gui_day_fri": "Fr",
        "gui_day_sat": "Sa",
        "gui_day_sun": "Su",
        # Full day names (for summary text)
        "gui_day_full_mon": "Mon",
        "gui_day_full_tue": "Tue",
        "gui_day_full_wed": "Wed",
        "gui_day_full_thu": "Thu",
        "gui_day_full_fri": "Fri",
        "gui_day_full_sat": "Sat",
        "gui_day_full_sun": "Sun",
        # Month full names
        "gui_month_1": "January", "gui_month_2": "February", "gui_month_3": "March",
        "gui_month_4": "April", "gui_month_5": "May", "gui_month_6": "June",
        "gui_month_7": "July", "gui_month_8": "August", "gui_month_9": "September",
        "gui_month_10": "October", "gui_month_11": "November", "gui_month_12": "December",
        # Card schedule summary templates (printf-style)
        "gui_summary_daily": "Daily at %s",
        "gui_summary_weekly": "%s at %s",      # "Mon, Wed, Fri" + "16:00"
        "gui_summary_weekly_all": "Every day at %s",
        "gui_summary_weekly_weekdays": "Weekdays at %s",
        "gui_summary_weekly_weekend": "Weekends at %s",
        "gui_summary_monthly": "Day %d of every month at %s",
        "gui_summary_yearly": "%s %d at %s",   # "July" + 15 + "16:00"

        # Settings — catch-up + skip-active + usage panel
        "gui_settings_catch_up_label": "Run missed tasks at app start (catch-up)",
        "gui_settings_skip_active_label": "Skip task if Claude was used recently",
        "gui_settings_lookback_hours": "Lookback (hours):",
        "gui_settings_usage_panel_label": "Show mini usage panel in bottom-right corner",

        # Usage panel
        "gui_usage_panel_title": "Claude Scheduler · Usage",
        "gui_usage_session_active": "Claude session active recently",
        "gui_usage_session_idle": "No recent Claude activity detected",
        "gui_usage_reset_in": "Estimated 5h reset in %s",
        "gui_usage_reset_idle": "Window not currently open",
        "gui_usage_last_run": "Last run",
        "gui_usage_next_run": "Next run",
    },

    "tr": {
        # ---- Logging / cmd_run ----
        "claude_starting": "Claude oturumu başlatılıyor (komut=%s, mesaj=%r)",
        "claude_not_found_log": (
            "Claude CLI bulunamadı. config.json içindeki 'claude_command' "
            "alanına tam yolu yazın. Aranan yerler: PATH, "
            "%%APPDATA%%\\Claude\\claude-code\\<sürüm>, %%APPDATA%%\\npm, "
            "%%LOCALAPPDATA%%\\Programs\\claude, ~\\.bun\\bin, ~\\.local\\bin"
        ),
        "claude_exit_code": "Claude çıkış kodu: %s",
        "claude_stdout": "STDOUT: %s",
        "claude_stderr": "STDERR: %s",
        "claude_timeout": "Claude komutu zaman aşımına uğradı (120s).",
        "claude_unexpected_error": "Beklenmeyen hata: %s",
        "claude_not_logged_in": (
            "Claude'a giriş yapılmamış. Bir terminal açıp bir kez 'claude' "
            "komutunu çalıştırın ve tarayıcıdaki giriş adımlarını tamamlayın. "
            "Bundan sonra zamanlanmış görev sorunsuz çalışacaktır."
        ),

        # ---- cmd_install ----
        "install_invalid_time": "Geçersiz saat formatı: %r. HH:MM bekleniyor (örn. 16:00).",
        "install_claude_missing": (
            "Claude CLI bulunamadı. Önce Claude Code'u kurun ya da %s "
            "dosyasında 'claude_command' alanına tam yolu yazın."
        ),
        "install_creating_task": "Günlük görev '%s' oluşturuluyor (saat %s)...",
        "install_success": "Tamam. Görev her gün %s'da çalışacak.",
        "install_failure": "Görev kaydedilemedi. Ayrıntı için log dosyasına bakın.",

        # ---- cmd_uninstall ----
        "uninstall_removing": "'%s' görevi siliniyor...",
        "uninstall_success": "Silindi.",
        "uninstall_not_found": "Görev zaten kayıtlı değildi, yapılacak bir şey yok.",

        # ---- tray task install/uninstall ----
        "install_tray_creating": "Tray uygulaması açılışta başlatılmak üzere kaydediliyor...",
        "install_tray_success": "Tray bir sonraki açılışta otomatik başlayacak.",
        "uninstall_tray_removing": "Tray otomatik başlatma görevi siliniyor...",
        "uninstall_tray_success": "Tray otomatik başlatma görevi silindi.",

        # ---- cmd_status ----
        "status_header": "=== Claude Scheduler durumu ===",
        "status_time": "Saat            : %s",
        "status_message": "Mesaj           : %s",
        "status_language": "Dil             : %s",
        "status_claude": "Claude CLI      : %s",
        "status_config_file": "Config dosyası  : %s",
        "status_log_file": "Log dosyası     : %s",
        "status_executable": "Çalıştırılabilir: %s",
        "status_tasks_header": "Zamanlanmış görevler:",
        "status_task_daily": "Günlük oturum",
        "status_task_tray": "Tray otomatik başlangıç",
        "status_registered": "kayıtlı",
        "status_not_registered": "kayıtlı DEĞİL",
        "status_not_found": "BULUNAMADI",

        # ---- cmd_find_claude ----
        "find_claude_found": "Bulundu: %s",
        "find_claude_not_found": "Claude CLI bulunamadı.",
        "find_claude_hint": "  Tam yolu şu dosyada 'claude_command' alanına yazın: %s",

        # ---- usage / errors ----
        "unknown_command": "Bilinmeyen komut: %s",

        # ---- Tray ----
        "tray_title": "Claude Scheduler",
        "tray_label_time": "Saat: %s",
        "tray_label_task_registered": "Görev: kayıtlı",
        "tray_label_task_missing": "Görev: kayıtlı değil",
        "tray_menu_run_now": "Şimdi çalıştır (test)",
        "tray_menu_status": "Durum bildirimi göster",
        "tray_menu_install_daily": "Günlük görevi kur",
        "tray_menu_uninstall_daily": "Günlük görevi iptal et",
        "tray_menu_login": "Claude'a giriş yap (interaktif)",
        "tray_menu_open_config": "Config dosyasını aç",
        "tray_menu_open_log": "Log dosyasını aç",
        "tray_menu_quit": "Çıkış",
        "tray_running_title": "Çalıştırılıyor",
        "tray_running_msg": "Claude'a %r gönderiliyor...",
        "tray_done_title": "Tamam",
        "tray_done_msg": "İşlem tamamlandı. Ayrıntı için log'a bakabilirsiniz.",
        "tray_login_failed_title": "Claude bulunamadı",
        "tray_login_failed_msg": "config.json içine 'claude_command' yolunu yazın.",
        "tray_login_started_title": "Giriş başlatıldı",
        "tray_login_started_msg": (
            "Claude için bir terminal açıldı. Tarayıcıdaki giriş akışını "
            "tamamlayın, ardından terminali kapatabilirsiniz."
        ),
        "tray_installed_title": "Kuruldu",
        "tray_installed_msg": "Günlük oturum %s'da çalışacak.",
        "tray_install_failed_title": "Hata",
        "tray_install_failed_msg": "Görev kurulamadı. Log dosyasına bakın.",
        "tray_removed_title": "Silindi",
        "tray_removed_msg": "Günlük oturum görevi iptal edildi.",
        "tray_status_lines": (
            "Saat: %(time)s\n"
            "Mesaj: %(message)s\n"
            "Claude: %(claude)s\n"
            "Günlük görev: %(daily)s\n"
            "Tray otomatik başlangıç: %(tray)s"
        ),
        "tray_value_yes": "evet",
        "tray_value_no": "hayır",
        "tray_menu_open_window": "Pencereyi aç",

        # ---- GUI ----
        "gui_window_title": "Claude Scheduler",
        "gui_tab_dashboard": "Pano",
        "gui_tab_settings": "Ayarlar",
        "gui_tab_log": "Günlük",

        "gui_section_status": "Durum",
        "gui_section_actions": "İşlemler",
        "gui_section_settings": "Yapılandırma",

        "gui_status_time": "Çalışma saati",
        "gui_status_message": "Mesaj",
        "gui_status_language": "Dil",
        "gui_status_claude": "Claude CLI",
        "gui_status_daily": "Günlük görev",
        "gui_status_tray": "Tray otomatik başlangıç",

        "gui_btn_run_now": "Şimdi çalıştır (test)",
        "gui_btn_login": "Claude'a giriş yap",
        "gui_btn_refresh": "Yenile",
        "gui_btn_install_daily": "Günlük görevi kur",
        "gui_btn_uninstall_daily": "Günlük görevi kaldır",
        "gui_btn_install_tray": "Tray otomatik başlangıcını kur",
        "gui_btn_uninstall_tray": "Tray otomatik başlangıcını kaldır",
        "gui_btn_save_settings": "Ayarları kaydet",
        "gui_btn_clear_log": "Günlüğü temizle",
        "gui_btn_open_log_file": "Günlüğü editörde aç",

        "gui_settings_time": "Çalışma saati (HH:MM):",
        "gui_settings_message": "Gönderilecek mesaj:",
        "gui_settings_language": "Dil:",
        "gui_settings_wake": "Bilgisayar uykudaysa uyandır",
        "gui_settings_help": (
            "Bu değerler config.json içinde saklanır. Saati değiştirip 'Ayarları "
            "kaydet'e bastığınızda, günlük görev zaten kayıtlıysa yeni saatle "
            "yeniden kaydetmek isteyip istemediğiniz sorulur."
        ),

        "gui_log_autoscroll": "Yeni satıra otomatik kaydır",

        "gui_dialog_error": "Hata",
        "gui_dialog_info": "Bilgi",
        "gui_dialog_confirm": "Onay",

        "gui_msg_running": "Test oturumu çalıştırılıyor...",
        "gui_msg_run_done": "Test bitti. Günlük sekmesine bakabilirsiniz.",
        "gui_msg_login_started": (
            "Claude yeni bir konsolda açıldı — oradaki tarayıcı giriş akışını tamamlayın."
        ),
        "gui_msg_installing": "Çalışıyor...",
        "gui_msg_done": "Tamam.",
        "gui_msg_settings_saved": "Ayarlar kaydedildi.",
        "gui_msg_settings_saved_full": "Ayarlar config.json dosyasına yazıldı.",
        "gui_msg_reinstall_after_save": (
            "Günlük görev zaten kayıtlı. Yeni çalışma saatiyle yeniden "
            "kaydetmek ister misiniz?"
        ),
        "gui_msg_confirm_uninstall_daily": (
            "Günlük Claude görevi Windows Görev Zamanlayıcı'dan silinsin mi?"
        ),
        "gui_msg_confirm_uninstall_tray": "Tray otomatik başlangıç görevi silinsin mi?",
        "gui_msg_confirm_clear_log": "Günlük dosyası tamamen temizlensin mi? Bu işlem geri alınamaz.",
        "gui_msg_login_help": (
            "Test 'Not logged in' hatasıyla başarısız olursa 'Claude'a giriş "
            "yap' düğmesine basın — Claude yeni bir terminalde açılır ve "
            "oradan bir kerelik tarayıcı OAuth akışını tamamlarsınız."
        ),

        # ---- GUI v2 (multi-task, sidebar, settings) ----
        "gui_app_title": "Claude Scheduler",
        "gui_app_tagline": "Günlük Claude Code oturumlarını zamanla",
        "gui_splash_loading": "Claude Scheduler yükleniyor...",
        "gui_nav_tasks": "Görevler",
        "gui_nav_settings": "Ayarlar",
        "gui_nav_logs": "Günlük",
        "gui_nav_about": "Hakkında",

        "gui_auth_unknown": "Giriş durumu bilinmiyor — Doğrula düğmesine basın",
        "gui_auth_logged_in": "Claude'a giriş yapıldı — görevler hazır",
        "gui_auth_logged_out": "Claude'a giriş yapılmadı — 'Claude'a giriş yap'a basın",
        "gui_auth_verifying": "Doğrulanıyor...",
        "gui_btn_verify_login": "Doğrula",
        "gui_btn_login_now": "Claude'a giriş yap",

        "gui_tasks_title": "Zamanlanmış görevler",
        "gui_tasks_subtitle": "Her görev kendi saatinde Claude'a kendi mesajını gönderir.",
        "gui_tasks_empty": "Henüz görev yok. Oluşturmak için '+ Yeni görev'e basın.",
        "gui_tasks_add": "+ Yeni görev",
        "gui_tasks_count": "%d görev",

        "gui_task_card_disabled": "(devre dışı)",
        "gui_task_card_run": "Şimdi çalıştır",
        "gui_task_card_edit": "Düzenle",
        "gui_task_card_delete": "Sil",
        "gui_task_card_enable": "Etkinleştir",
        "gui_task_card_disable": "Devre dışı bırak",
        "gui_task_card_registered": "Windows'ta zamanlandı",
        "gui_task_card_not_registered": "Windows zamanlayıcısına kayıtlı değil",

        "gui_task_dlg_new": "Yeni görev",
        "gui_task_dlg_edit": "Görevi düzenle",
        "gui_task_field_name": "Görev adı",
        "gui_task_field_name_hint": "Kısa bir etiket, örn. 'Sabah toplantısı'",
        "gui_task_field_time": "Çalışma saati (HH:MM, 24 saat)",
        "gui_task_field_message": "Gönderilecek mesaj",
        "gui_task_field_enabled": "Etkin",
        "gui_task_btn_save": "Kaydet",
        "gui_task_btn_cancel": "İptal",
        "gui_task_validation_name": "Lütfen bir görev adı girin.",
        "gui_task_validation_time": "Saat HH:MM formatında olmalı (örn. 09:30).",
        "gui_task_validation_message": "Mesaj boş olamaz.",
        "gui_task_confirm_delete": "'%s' görevi silinsin mi? İlişkili Windows görevi de silinir.",

        "gui_settings_title": "Ayarlar",
        "gui_settings_section_appearance": "Görünüm",
        "gui_settings_section_behavior": "Davranış",
        "gui_settings_section_advanced": "Gelişmiş",
        "gui_settings_appearance_mode": "Tema modu",
        "gui_settings_appearance_dark": "Koyu",
        "gui_settings_appearance_light": "Açık",
        "gui_settings_appearance_system": "Sistemi takip et",
        "gui_settings_color_theme": "Vurgu rengi",
        "gui_settings_lang": "Dil",
        "gui_settings_wake_label": "Görev tetiklendiğinde bilgisayar uykudaysa uyandır",
        "gui_settings_tray_autostart_label": "Tray ikonunu açılışta otomatik başlat",
        "gui_settings_start_in_tray_label": "Uygulamayı açarken tray'e küçült",
        "gui_settings_claude_path_label": "Claude CLI yolu (boş bırakırsanız otomatik bulunur)",
        "gui_settings_claude_path_browse": "Gözat...",
        "gui_settings_save": "Ayarları kaydet",
        "gui_settings_saved": "Ayarlar kaydedildi.",
        "gui_settings_restart_hint": "Tema değişiklikleri anında uygulanır. Diğer ayarlar bir sonraki başlatmada etkin olur.",

        "gui_logs_title": "Etkinlik günlüğü",
        "gui_logs_subtitle": "scheduler.log dosyasından canlı güncellemeler — görev çalışmaları, hatalar, auth olayları.",
        "gui_logs_btn_clear": "Günlüğü temizle",
        "gui_logs_btn_open_file": "Editörde aç",
        "gui_logs_autoscroll": "Otomatik kaydır",
        "gui_logs_confirm_clear": "Günlük dosyası temizlensin mi? Geri alınamaz.",

        "gui_about_title": "Claude Scheduler hakkında",
        "gui_about_version": "Sürüm %s",
        "gui_about_description": (
            "Windows için günlük Claude Code istemlerini zamanlanmış olarak "
            "çalıştıran resmi olmayan bir araç. İstediğiniz kadar görev "
            "yapılandırın — her biri kendi saatinde kendi mesajını gönderir."
        ),
        "gui_about_claude": "Claude CLI:",
        "gui_about_config": "Yapılandırma dosyası:",
        "gui_about_log": "Günlük dosyası:",
        "gui_about_open_folder": "Veri klasörünü aç",

        "gui_dialog_yes": "Evet",
        "gui_dialog_no": "Hayır",
        "gui_dialog_ok": "Tamam",
        "gui_dialog_cancel": "İptal",

        "gui_minimized_title": "Claude Scheduler",
        "gui_minimized_message": "Uygulama hâlâ sistem tepsisinde çalışıyor.",
        "gui_minimized_message_first": "Pencere kapatıldı ama uygulama sistem tepsisinde çalışmaya devam ediyor. Tamamen kapatmak için tray ikonuna sağ tıklayıp Çıkış'ı seçin.",

        "gui_auth_verify_progress": "Claude oturumu doğrulanıyor...",
        "gui_auth_btn_login_compact": "Giriş yap",

        # Profile chip
        "gui_profile_logged_in": "Bağlı",
        "gui_profile_logged_out": "Giriş yapılmadı",
        "gui_profile_verifying": "Doğrulanıyor...",
        "gui_profile_unknown": "Bilinmiyor",
        "gui_profile_menu_open": "Claude profilini aç (web)",
        "gui_profile_menu_verify": "Oturumu doğrula",
        "gui_profile_menu_logout": "Çıkış yap (Claude CLI'ı açar)",
        "gui_profile_menu_about_account": "Hesap bilgisi",
        "gui_profile_logout_confirm_title": "Claude'dan çıkış yap",
        "gui_profile_logout_confirm_msg": (
            "Bir Claude terminali açılacak. Orada /logout yazıp çıkış akışını "
            "tamamlayın, ardından terminali kapatın. Devam edelim mi?"
        ),

        # Task mode selector
        "gui_task_field_mode": "Gönderim yolu",
        "gui_task_mode_cli": "Claude CLI (sessiz, hızlı)",
        "gui_task_mode_desktop": "Claude Desktop uygulaması (UI otomasyonu)",
        "gui_task_mode_help_cli": (
            "claude CLI üzerinden tek seferlik prompt yollar. Tamamen "
            "arka planda, hiç UI gösterilmez. Günlük arka plan çalışmaları "
            "için ideal."
        ),
        "gui_task_mode_help_desktop": (
            "Claude Desktop uygulamasını UI otomasyonu ile sürer: "
            "penceresine focus alır, yeni chat açar, mesajını yazar ve "
            "Enter'a basar. Mesajın Desktop session pencerenize sayılmasını "
            "istiyorsanız bu modu seçin. Claude Desktop açık olmalıdır."
        ),
        "gui_task_field_new_chat": "Yeni chat başlat (önerilen)",
        "gui_task_mode_unavailable": (
            "UI otomasyon kütüphaneleri yüklü değil. Uygulamayı yeniden "
            "kurun ya da: pip install pyautogui pygetwindow pyperclip"
        ),
        "gui_task_desktop_not_running": (
            "Claude Desktop şu anda çalışmıyor. Tetiklendiği zaman çalışıyor "
            "olmazsa görev hata verecek."
        ),

        # Schedule
        "gui_task_field_schedule": "Zamanlama",
        "gui_task_schedule_daily": "Günlük",
        "gui_task_schedule_weekly": "Haftalık",
        "gui_task_schedule_monthly": "Aylık",
        "gui_task_schedule_yearly": "Yıllık",
        "gui_task_field_days": "Günler",
        "gui_task_preset_weekdays": "Hafta içi",
        "gui_task_preset_weekend": "Hafta sonu",
        "gui_task_preset_everyday": "Her gün",
        "gui_task_field_day_of_month": "Ayın günü",
        "gui_task_field_month": "Ay",
        "gui_task_field_day": "Gün",
        "gui_task_validation_days": "Haftanın en az bir gününü seçin.",
        "gui_task_validation_day_of_month": "Gün 1 ile 31 arasında olmalı.",
        # 2-letter day abbreviations (Pzt..Paz)
        "gui_day_mon": "Pt",
        "gui_day_tue": "Sa",
        "gui_day_wed": "Ça",
        "gui_day_thu": "Pe",
        "gui_day_fri": "Cu",
        "gui_day_sat": "Ct",
        "gui_day_sun": "Pa",
        # Full day names
        "gui_day_full_mon": "Pzt",
        "gui_day_full_tue": "Sal",
        "gui_day_full_wed": "Çar",
        "gui_day_full_thu": "Per",
        "gui_day_full_fri": "Cum",
        "gui_day_full_sat": "Cmt",
        "gui_day_full_sun": "Paz",
        # Month full names
        "gui_month_1": "Ocak", "gui_month_2": "Şubat", "gui_month_3": "Mart",
        "gui_month_4": "Nisan", "gui_month_5": "Mayıs", "gui_month_6": "Haziran",
        "gui_month_7": "Temmuz", "gui_month_8": "Ağustos", "gui_month_9": "Eylül",
        "gui_month_10": "Ekim", "gui_month_11": "Kasım", "gui_month_12": "Aralık",
        # Card schedule summary templates
        "gui_summary_daily": "Her gün %s",
        "gui_summary_weekly": "%s, saat %s",
        "gui_summary_weekly_all": "Her gün %s",
        "gui_summary_weekly_weekdays": "Hafta içi %s",
        "gui_summary_weekly_weekend": "Hafta sonu %s",
        "gui_summary_monthly": "Her ayın %d'inde, saat %s",
        "gui_summary_yearly": "%s ayının %d'i, saat %s",

        # Settings — catch-up + skip-active + usage panel
        "gui_settings_catch_up_label": "Açılışta kaçırılmış görevleri çalıştır (catch-up)",
        "gui_settings_skip_active_label": "Claude yakın zamanda kullanıldıysa görevi atla",
        "gui_settings_lookback_hours": "Bakış penceresi (saat):",
        "gui_settings_usage_panel_label": "Sağ alt köşede mini kullanım panelini göster",

        # Usage panel
        "gui_usage_panel_title": "Claude Scheduler · Kullanım",
        "gui_usage_session_active": "Claude oturumu yakın zamanda aktif",
        "gui_usage_session_idle": "Yakın zamanda Claude aktivitesi yok",
        "gui_usage_reset_in": "Tahmini 5h reset: %s",
        "gui_usage_reset_idle": "Pencere şu an açık değil",
        "gui_usage_last_run": "Son çalışma",
        "gui_usage_next_run": "Sıradaki çalışma",
    },
}

_current_lang = "en"


def set_lang(lang: str) -> None:
    """Aktif dili ayarla. Bilinmeyen kod 'en' yapılır."""
    global _current_lang
    _current_lang = lang if lang in TRANSLATIONS else "en"


def get_lang() -> str:
    return _current_lang


def t(key: str, *args) -> str:
    """Anahtardan dize döndür. Eksikse İngilizce'ye, o da yoksa anahtara fallback."""
    val = (
        TRANSLATIONS.get(_current_lang, {}).get(key)
        or TRANSLATIONS["en"].get(key)
        or key
    )
    if args:
        try:
            return val % args
        except TypeError:
            return val
    return val
