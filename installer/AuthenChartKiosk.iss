; AuthenChart Kiosk — ตัวติดตั้ง (Inno Setup 6)
; build:  ISCC.exe /DAppVersion=1.0.0 installer\AuthenChartKiosk.iss
; ต้อง build ตัวโปรแกรมด้วย PyInstaller ไว้ที่ dist-release\AuthenChartKiosk.exe ก่อน
; ผลลัพธ์: dist-release\AuthenChartKiosk-Setup.exe

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; ⚠️ ห้ามเปลี่ยน AppId — ใช้ระบุว่าเป็นโปรแกรมเดิมตอนอัปเดต/ถอนการติดตั้ง
AppId={{2FF2E405-6303-4E96-B88E-E22922FEE745}
AppName=AuthenChart Kiosk
AppVersion={#AppVersion}
AppVerName=AuthenChart Kiosk {#AppVersion}
AppPublisher=AuthenChart
VersionInfoVersion={#AppVersion}
; ค่าเริ่มต้น C:\Program Files\AuthenChart Kiosk — ผู้ใช้เปลี่ยนได้ในหน้า "Select Destination Location"
DefaultDirName={autopf}\AuthenChart Kiosk
DisableDirPage=no
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist-release
OutputBaseFilename=AuthenChartKiosk-Setup
SetupIconFile=..\logo.ico
UninstallDisplayIcon={app}\AuthenChartKiosk.exe
UninstallDisplayName=AuthenChart Kiosk
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; ปิดโปรแกรมที่เปิดอยู่ก่อนติดตั้งทับ (กันไฟล์ถูกล็อก)
CloseApplications=force
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "สร้าง shortcut บน Desktop"; GroupDescription: "ตัวเลือกเพิ่มเติม:"

[Files]
Source: "..\dist-release\AuthenChartKiosk.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\logo.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\AuthenChart Kiosk"; Filename: "{app}\AuthenChartKiosk.exe"; IconFilename: "{app}\logo.ico"
Name: "{autodesktop}\AuthenChart Kiosk"; Filename: "{app}\AuthenChartKiosk.exe"; IconFilename: "{app}\logo.ico"; Tasks: desktopicon

[InstallDelete]
; v1.0.x สร้าง shortcut ใน Startup ไว้ — ตอนนี้โปรแกรมลงทะเบียนเปิดอัตโนมัติเอง (HKCU Run) ลบทิ้งกันเปิดซ้อน
Type: files; Name: "{commonstartup}\AuthenChart Kiosk.lnk"
Type: files; Name: "{userstartup}\AuthenChart Kiosk.lnk"

[Run]
; เปิดอัตโนมัติเมื่อเปิดเครื่อง: โปรแกรมลงทะเบียนเองตอนเปิดครั้งแรก (ปิดได้ในเมนูตั้งค่า)
; runasoriginaluser — เปิดด้วยสิทธิ์ผู้ใช้ปกติ ไม่ใช่ admin (config/cookie จะได้อยู่ใน %LOCALAPPDATA% ของผู้ใช้คนนั้น)
Filename: "{app}\AuthenChartKiosk.exe"; Description: "เปิด AuthenChart Kiosk ตอนนี้"; Flags: nowait postinstall runasoriginaluser

[Code]
procedure KillRunningApp();
var
  ResultCode: Integer;
begin
  { PyInstaller onefile มี 2 โปรเซสชื่อเดียวกัน — /T ปิดทั้งต้นไม้ }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM AuthenChartKiosk.exe', '', SW_HIDE,
       ewWaitUntilTerminated, ResultCode);
  Sleep(800);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  KillRunningApp();
  Result := '';
end;

function InitializeUninstall(): Boolean;
begin
  KillRunningApp();
  Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  { ลบรายการเปิดอัตโนมัติที่โปรแกรมลงทะเบียนไว้ }
  if CurUninstallStep = usPostUninstall then
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'AuthenChartKiosk');
end;
