; Claude Scheduler v2 - Inno Setup Installer Script
; Build: ISCC.exe installer.iss
; Output: dist\ClaudeScheduler-Setup.exe

#define MyAppName "Claude Scheduler"
#define MyAppVersion "0.1.4"
#define MyAppPublisher "Claude Scheduler"
#define MyAppExeName "claude_scheduler.exe"

[Setup]
AppId={{8F2C7D4A-5B91-4E3F-A6C2-1E9F8D7B3A4C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\ClaudeScheduler
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist
OutputBaseFilename=ClaudeScheduler-Setup-v0.1.4
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=assets\app.ico
LanguageDetectionMethod=none
ShowLanguageDialog=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[CustomMessages]
english.PathPageCaption=Claude PATH setup
english.PathPageDescription=Make the "claude" command available in any terminal?
english.PathPageSubCaption=%1%n%nIf you add Claude to PATH you can run "claude" directly from CMD/PowerShell. NOTE: a versioned folder (...\claude-code\<version>\) is added; when Claude updates you may need to refresh PATH manually. If you'd rather not maintain it, skip this — Claude Scheduler always finds the newest version automatically.
english.PathPageOptAdd=Add Claude to my user PATH (direct terminal access)
english.PathPageOptSkip=Skip — Claude Scheduler will auto-detect (recommended)
english.PathPageClaudeFound=Claude found at: %1
english.PathPageClaudeMissing=Claude not detected. You can continue — Claude Scheduler will retry on first run. If you don't have Claude Code yet, install it from https://claude.ai/download

turkish.PathPageCaption=Claude PATH ayarı
turkish.PathPageDescription="claude" komutuna her terminalden ulaşmak ister misiniz?
turkish.PathPageSubCaption=%1%n%nClaude'u PATH'e eklerseniz CMD/PowerShell'den doğrudan "claude" yazabilirsiniz. NOT: Sürümlü bir klasör (...\claude-code\<sürüm>\) PATH'e eklenir; Claude güncellendiğinde PATH'i elle yenilemeniz gerekebilir. Bakım yapmak istemiyorsanız eklemeyin — Claude Scheduler zaten her çalıştığında en yeni sürümü otomatik bulur.
turkish.PathPageOptAdd=Claude'u kullanıcı PATH'ime ekle (terminalden direkt erişim)
turkish.PathPageOptSkip=Eklemeden devam et — Claude Scheduler kendisi bulacak (önerilen)
turkish.PathPageClaudeFound=Claude bulundu: %1
turkish.PathPageClaudeMissing=Claude bulunamadı. Devam edebilirsiniz — Claude Scheduler ilk çalıştığında yeniden arayacaktır. Henüz kurulu değilse: https://claude.ai/download

english.StatusInstallingTray=Registering tray autostart task...
english.StatusAddingToPath=Adding Claude to user PATH...
english.StatusMigrating=Migrating any previous configuration...
english.PostStartGui=Open Claude Scheduler now

turkish.StatusInstallingTray=Tray otomatik başlatma görevi kaydediliyor...
turkish.StatusAddingToPath=Claude kullanıcı PATH'ine ekleniyor...
turkish.StatusMigrating=Önceki yapılandırmalar güncelleniyor...
turkish.PostStartGui=Claude Scheduler'ı şimdi aç

english.MenuWindow=Claude Scheduler
english.MenuTray=Tray (system tray icon)
english.MenuOpenConfig=Open configuration file
english.MenuOpenLogs=Open data folder

turkish.MenuWindow=Claude Scheduler
turkish.MenuTray=Tray (sistem tepsisi ikonu)
turkish.MenuOpenConfig=Yapılandırma dosyasını aç
turkish.MenuOpenLogs=Veri klasörünü aç

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\claude_scheduler.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "assets\app.ico"; DestDir: "{app}\assets"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\{#MyAppName}\{cm:MenuWindow}"; Filename: "{app}\{#MyAppExeName}"; Parameters: "gui"; IconFilename: "{app}\assets\app.ico"
Name: "{userprograms}\{#MyAppName}\{cm:MenuTray}"; Filename: "{app}\{#MyAppExeName}"; Parameters: "tray"; IconFilename: "{app}\assets\app.ico"
Name: "{userprograms}\{#MyAppName}\{cm:MenuOpenConfig}"; Filename: "{userappdata}\ClaudeScheduler\config.json"
Name: "{userprograms}\{#MyAppName}\{cm:MenuOpenLogs}"; Filename: "{userappdata}\ClaudeScheduler"
Name: "{userprograms}\{#MyAppName}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Parameters: "gui"; Tasks: desktopicon; IconFilename: "{app}\assets\app.ico"

[Code]
var
  PathPage: TInputOptionWizardPage;
  ClaudeFoundPath: String;
  ClaudeVersionDir: String;

function FindLatestClaudeVersion(): String;
var
  Root, Best, Cur, CurName: String;
  Found: Boolean;
  Rec: TFindRec;
begin
  Result := '';
  Root := ExpandConstant('{userappdata}\Claude\claude-code');
  if not DirExists(Root) then
    Exit;
  Best := '';
  Found := FindFirst(Root + '\*', Rec);
  try
    while Found do
    begin
      if (Rec.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
      begin
        CurName := Rec.Name;
        if (CurName <> '.') and (CurName <> '..') then
        begin
          if Best = '' then
            Best := CurName
          else if CompareStr(CurName, Best) > 0 then
            Best := CurName;
        end;
      end;
      Found := FindNext(Rec);
    end;
  finally
    FindClose(Rec);
  end;
  if Best <> '' then
  begin
    Cur := Root + '\' + Best;
    if FileExists(Cur + '\claude.exe') then
    begin
      ClaudeVersionDir := Cur;
      Result := Cur + '\claude.exe';
    end;
  end;
end;

function ClaudeStatusLine(): String;
begin
  if ClaudeFoundPath <> '' then
    Result := Format(CustomMessage('PathPageClaudeFound'), [ClaudeFoundPath])
  else
    Result := CustomMessage('PathPageClaudeMissing');
end;

procedure InitializeWizard();
begin
  ClaudeFoundPath := FindLatestClaudeVersion();

  PathPage := CreateInputOptionPage(wpSelectDir,
    CustomMessage('PathPageCaption'),
    CustomMessage('PathPageDescription'),
    Format(CustomMessage('PathPageSubCaption'), [ClaudeStatusLine()]),
    True, False);
  PathPage.Add(CustomMessage('PathPageOptAdd'));
  PathPage.Add(CustomMessage('PathPageOptSkip'));
  PathPage.SelectedValueIndex := 1;
end;

function ShouldAddToPath(): Boolean;
begin
  Result := PathPage.SelectedValueIndex = 0;
end;

function GetClaudeVersionDir(Param: String): String;
begin
  Result := ClaudeVersionDir;
end;

function GetLanguageCode(Param: String): String;
begin
  if ActiveLanguage() = 'turkish' then
    Result := 'tr'
  else
    Result := 'en';
end;

[Run]
; 1) Eski tek-gorev seman varsa migrasyona zorla. Bu islem hem eski Windows
;    gorevini siler hem config.json'i yeni semaya cevirir.
Filename: "{app}\{#MyAppExeName}"; Parameters: "migrate"; \
  StatusMsg: "{cm:StatusMigrating}"; \
  Flags: runhidden waituntilterminated

; 2) Initial config (sadece dil tercihini yansit). Migrate komutu zaten config'i
;    olusturmus olur — sadece dili guncelliyoruz.
Filename: "powershell.exe"; \
  Parameters: "-NoProfile -ExecutionPolicy Bypass -Command ""$dir = Join-Path $env:APPDATA 'ClaudeScheduler'; New-Item -Path $dir -ItemType Directory -Force | Out-Null; $cfgPath = Join-Path $dir 'config.json'; $cfg = if (Test-Path $cfgPath) {{ Get-Content $cfgPath -Raw | ConvertFrom-Json }} else {{ [pscustomobject]@{{}} }}; $cfg | Add-Member -NotePropertyName language -NotePropertyValue '{code:GetLanguageCode}' -Force; $cfg | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 $cfgPath"""; \
  Flags: runhidden waituntilterminated

; 3) Tray autostart — sessizce her zaman kur (artik kullaniciya sorulmuyor).
Filename: "{app}\{#MyAppExeName}"; Parameters: "install-tray"; \
  StatusMsg: "{cm:StatusInstallingTray}"; \
  Flags: runhidden waituntilterminated

; 4) PATH ekle (kullanici sectiyse).
Filename: "powershell.exe"; \
  Parameters: "-NoProfile -ExecutionPolicy Bypass -Command ""$dir = '{code:GetClaudeVersionDir}'; if ($dir -and (Test-Path $dir)) {{ $cur = [Environment]::GetEnvironmentVariable('Path','User'); if ($cur -notlike ('*' + $dir + '*')) {{ [Environment]::SetEnvironmentVariable('Path', ($cur.TrimEnd(';') + ';' + $dir), 'User') }} }}"""; \
  StatusMsg: "{cm:StatusAddingToPath}"; \
  Check: ShouldAddToPath; \
  Flags: runhidden waituntilterminated

; 5) Postinstall: GUI'yi ac.
Filename: "{app}\{#MyAppExeName}"; Parameters: "gui"; \
  Description: "{cm:PostStartGui}"; \
  Flags: nowait postinstall skipifsilent

[UninstallRun]
; Tum app gorevlerini ve tray'i sil. ClaudeSched_* prefix'li gorevler icin
; PowerShell ile dolasiyoruz cunku adlari onceden bilinmiyor.
Filename: "{app}\{#MyAppExeName}"; Parameters: "uninstall-tray"; RunOnceId: "RemoveTrayTask"; Flags: runhidden
Filename: "powershell.exe"; \
  Parameters: "-NoProfile -ExecutionPolicy Bypass -Command ""Get-ScheduledTask -TaskName 'ClaudeSched_*' -ErrorAction SilentlyContinue | Unregister-ScheduledTask -Confirm:$false"""; \
  RunOnceId: "RemoveAllAppTasks"; Flags: runhidden

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
