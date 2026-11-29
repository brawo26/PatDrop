[Setup]
AppName=PatDrop
AppVersion=3.1.0
AppPublisher=PatDrop
DefaultDirName={autopf}\PatDrop
DefaultGroupName=PatDrop
UninstallDisplayIcon={app}\PatDrop.exe
OutputDir=installer
OutputBaseFilename=PatDrop-Setup
SetupIconFile=patdrop.ico
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[CustomMessages]
english.DesktopIcon=Create a desktop shortcut
english.AutoStart=Start PatDrop automatically with Windows
english.LaunchApp=Launch PatDrop
english.FirewallMsg=Allowing PatDrop through Windows Firewall (local Wi-Fi)...
turkish.DesktopIcon=Masaüstü kısayolu oluştur
turkish.AutoStart=Windows ile birlikte başlat
turkish.LaunchApp=PatDrop'u başlat
turkish.FirewallMsg=PatDrop için Windows Güvenlik Duvarı izni ayarlanıyor...

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; Flags: unchecked
Name: "autostart"; Description: "{cm:AutoStart}"

[Files]
Source: "dist\PatDrop\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\PatDrop"; Filename: "{app}\PatDrop.exe"
Name: "{autodesktop}\PatDrop"; Filename: "{app}\PatDrop.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "PatDrop"; ValueData: """{app}\PatDrop.exe"" --minimized"; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""PatDrop"""; Flags: runhidden; StatusMsg: "{cm:FirewallMsg}"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""PatDrop"" dir=in action=allow program=""{app}\PatDrop.exe"" enable=yes profile=private,public"; Flags: runhidden; StatusMsg: "{cm:FirewallMsg}"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""PatDrop Port 5000"""; Flags: runhidden; StatusMsg: "{cm:FirewallMsg}"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""PatDrop Port 5000"" dir=in action=allow protocol=TCP localport=5000 enable=yes profile=private,public"; Flags: runhidden; StatusMsg: "{cm:FirewallMsg}"
Filename: "{app}\PatDrop.exe"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""PatDrop"""; Flags: runhidden; RunOnceId: "RemovePatDropFW"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""PatDrop Port 5000"""; Flags: runhidden; RunOnceId: "RemovePatDropPortFW"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM PatDrop.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(500);
  Result := '';
end;
