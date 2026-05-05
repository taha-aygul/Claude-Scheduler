# Claude Scheduler

Windows masaüstü uygulaması — Claude Code oturumlarını günlük/haftalık/aylık/yıllık olarak zamanlanmış mesajlarla otomatik başlatır. Sistem tepsisinde yaşar, koyu tema GUI ile yönetilir.

> **Not:** Anthropic Mayıs 2026'da resmi **[Claude Code Routines](https://code.claude.com/docs/en/routines)** feature'ını çıkardı (Pro/Max/Team/Enterprise planlarında). Çoğu kullanıcı için bu uygulamadan **daha basit ve güvenilir** çözüm — bulut tarafında çalışır, makineniz kapalıyken bile tetiklenir. Bu repo, Routines'ten önce yapılan local-first alternatif. Şu durumlarda hâlâ mantıklı: Routines plan kapsamı dışındaysanız, lokal çalıştırma kontrolü tercih ediyorsanız, veya Claude Desktop UI'ına otomatik mesaj göndermek istiyorsanız.

## Özellikler

- **Multi-task scheduling** — istediğiniz kadar görev tanımlayın, her birinin kendi saati ve mesajı olur
- **Esnek tekrarlar** — daily, weekly (gün seçimli), monthly (ayın günü), yearly (ay + gün)
- **Windows Task Scheduler entegrasyonu** — görevler XML ile kaydedilir, OS-native zamanlama
- **WakeToRun** — bilgisayar uyku modundaysa görev saatinde uyandırır
- **Modern GUI** (customtkinter) — sidebar nav, mor/mavi accent, canlı log viewer, profile chip
- **Single-process tray + window** — X butonu pencereyi tray'e gizler; tray Quit gerçekten kapatır
- **Auto autostart** — `HKCU\...\Run` registry entry'si, Settings → Startup Apps'te toggle edilebilir
- **CLI mode + Desktop UI mode (opsiyonel)** — pyautogui ile Claude Desktop app'ine de mesaj sürebilir
- **TR/EN dil desteği** — installer'dan ve uygulama içinden
- **Otomatik Claude CLI keşfi** — `%APPDATA%\Claude\claude-code\<version>\claude.exe` versiyonlu native install dahil tüm yaygın konumları tarar

## Kurulum (son kullanıcı)

`dist/ClaudeScheduler-Setup-v0.1.1.exe` çalıştırın. Yönetici hakkı gerekmez. Wizard:
1. Dil (Türkçe / English)
2. Kurulum dizini (default `%LOCALAPPDATA%\Programs\ClaudeScheduler`)
3. Claude PATH ayarı (opsiyonel)
4. Kurulum sonunda GUI açılır

## Kullanım

GUI başlangıçta auto-verify yapar — Claude'a giriş yapmadıysanız sağ üstteki kırmızı "Not logged in" göstergesinden butona basıp giriş yapın (yeni terminal açılır, browser OAuth flow'u tamamlayın).

Sonra **Tasks → "+ New task"**:
- **Name:** "Daily session opener"
- **Schedule:** Daily / Weekly / Monthly / Yearly seçimi
  - Weekly seçtiyseniz hızlı preset (Hafta içi / Hafta sonu / Her gün) veya tek tek günleri tıklayın
- **Time:** HH:MM
- **Message:** "merhaba"
- **Send via:** Claude CLI (default — sessiz, hızlı) veya Claude Desktop app (UI automation, mesaj Desktop chat history'sinde gözükür)
- Save

X butonu pencereyi tray'e gizler. Tray sağ tık → "Quit" gerçekten kapatır.

## Geliştirme

### Bağımlılıklar
- Python 3.10+
- `pyinstaller pystray pillow customtkinter pyautogui pygetwindow pyperclip`
- [Inno Setup 6](https://jrsoftware.org/isinfo.php) (installer için): `winget install JRSoftware.InnoSetup`

### Build
```cmd
build.bat
```
Sırayla yapar: `assets/app.ico` üret → PyInstaller `--onefile --noconsole` derle → Inno Setup ile installer üret.

Çıktı: `dist/claude_scheduler.exe` ve `dist/ClaudeScheduler-Setup-vX.Y.Z.exe`.

### Mimari
| Dosya | Sorumluluk |
|---|---|
| `claude_scheduler.py` | Çekirdek motor: config, multi-task data model, Windows Task Scheduler XML üretimi, Claude CLI keşfi, schedule type'a göre `<CalendarTrigger>` blokları, registry autostart, CLI giriş noktaları (`gui`, `tray`, `run-task <id>`, `install-tray`, `uninstall-tray`, `migrate`) |
| `claude_gui.py` | customtkinter GUI: SchedulerApp, sidebar nav, ProfileChip, JellyMascot, TasksPage, SettingsPage, LogsPage, AboutPage, TaskDialog, DayOfWeekSelector, integrated pystray tray |
| `claude_tray.py` | Backward-compat shim — eski `tray` komutu hâlâ buraya redirect olur |
| `ui_automation.py` | Opsiyonel Claude Desktop UI automation: pencere tespit, `pyautogui` ile Ctrl+N + clipboard paste + Enter |
| `i18n.py` | TR/EN çeviri sözlüğü, basit `t(key, *args)` API'si |
| `generate_icon.py` | `assets/app.ico` ve PNG varyantlarını programatik üretir (mor gradient daire + beyaz "C") |
| `installer.iss` | Inno Setup script — UTF-8 BOM, çift-dilli wizard, `[CustomMessages]` |
| `build.bat` | PyInstaller + ISCC pipeline |

### Veri modeli
Config: `%APPDATA%\ClaudeScheduler\config.json`
```json
{
  "language": "en",
  "wake_computer": true,
  "claude_command": "",
  "appearance_mode": "dark",
  "auth_verified": true,
  "tasks": [
    {
      "id": "abc12345",
      "name": "Daily session opener",
      "time": "16:00",
      "message": "merhaba",
      "enabled": true,
      "mode": "cli",
      "schedule_type": "weekly",
      "days_of_week": [0, 1, 2, 3, 4],
      "day_of_month": 1,
      "month_of_year": 1,
      "new_chat": true
    }
  ]
}
```

Her task → `ClaudeSched_<id>` adıyla Windows scheduled task'i. `schedule_type`'a göre XML şu blokları üretir:
- `daily` → `<ScheduleByDay>`
- `weekly` → `<ScheduleByWeek><DaysOfWeek><Monday/>...</DaysOfWeek>`
- `monthly` → `<ScheduleByMonth>` + tüm aylar + `<Day>N</Day>`
- `yearly` → `<ScheduleByMonth>` + tek ay + `<Day>N</Day>`

Log: `%APPDATA%\ClaudeScheduler\scheduler.log`

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| Tray ikonu görünmüyor | `scheduler.log`'a bakın — "Tray icon registered and visible" satırı olmalı. Yoksa pystray hata vermiştir. |
| Görev tetiklenmiyor | `schtasks /Query /TN ClaudeSched_<id> /XML` ile XML'i doğrulayın. Windows Task Scheduler History'den son çalışma sonucuna bakın. |
| "Not logged in" döngüsü | `claude` komutunu terminalden bir kez çalıştırın, browser OAuth akışını **tamamen** bitirin (terminale `>` prompt'u inene kadar bekleyin), sonra retry. |
| Açılışta otomatik başlamıyor | Settings → Apps → Startup → "ClaudeScheduler" toggle "On" mu kontrol edin. Yoksa GUI'yi tek sefer açın, defensive check otomatik kayıt eder. |

## Lisans

TBD — kişisel proje.
