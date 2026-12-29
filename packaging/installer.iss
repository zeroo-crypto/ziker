; Inno Setup configuration. packaging/build.ps1 gives the version number (ISCC /DVersion=...).
; Installs for the current user, so no administrator is needed.

#ifndef Version
  #error Jalankan packaging\build.ps1, yang mengisi nomor versinya
#endif
#define Name "ZIKer"

[Setup]
; Never change AppId: Windows uses it to recognize an earlier version.
AppId={{C2E1B0A7-93D4-4F6B-8A5E-6D1F27B9E350}
AppName={#Name}
AppVersion={#Version}
AppVerName={#Name} {#Version}
AppPublisher=ZIKer
VersionInfoVersion={#Version}
DefaultDirName={autopf}\{#Name}
DisableDirPage=auto
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
AppMutex=ZIKer.App,ZEROo.PDFAgent
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#Name}.exe
UninstallDisplayName={#Name}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
OutputDir=..\dist
OutputBaseFilename=ZIKer-{#Version}-setup

[Languages]
Name: "id"; MessagesFile: "compiler:Default.isl,Indonesian.isl"

[Tasks]
Name: "desktopicon"; Description: "Buat pintasan di &desktop"; Flags: unchecked

[InstallDelete]
; Libraries of an earlier version must not stay behind.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\{#Name}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#Name}"; Filename: "{app}\{#Name}.exe"
Name: "{autodesktop}\{#Name}"; Filename: "{app}\{#Name}.exe"; Tasks: desktopicon
Name: "{autodesktop}\{#Name}"; Filename: "{app}\{#Name}.exe"; Check: KeepsOldIcon

[Run]
Filename: "{app}\{#Name}.exe"; Description: "Buka {#Name}"; Flags: nowait postinstall skipifsilent

[Code]
{ Before the name ZIKer the application was called ZEROo PDF Agent, with an AppId of its own. }
const
  OldKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{7B0C4D2E-5B7E-4C1B-9C55-2F0F6A3D81E4}_is1';

var
  HadOldIcon: Boolean;

{ Whoever had the old shortcut on the desktop gets the new one. Read here, before the old program is removed. }
function InitializeSetup: Boolean;
begin
  HadOldIcon := FileExists(ExpandConstant('{autodesktop}\ZEROo PDF Agent.lnk'));
  Result := True;
end;

function KeepsOldIcon: Boolean;
begin
  Result := HadOldIcon and not WizardIsTaskSelected('desktopicon');
end;

{ Removes the program under its old name. Its settings and log stay; ZIKer takes them over at the first start. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Uninstaller: String;
  Code, Turn: Integer;
begin
  Result := '';
  { Without the entry in the registry, the old program can still stand in its usual folder. }
  if RegQueryStringValue(HKCU, OldKey, 'UninstallString', Uninstaller) then
    Uninstaller := RemoveQuotes(Uninstaller)
  else
    Uninstaller := ExpandConstant('{autopf}\ZEROo PDF Agent\unins000.exe');
  if not FileExists(Uninstaller) then
    Exit;
  Exec(Uninstaller, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, Code);
  { The uninstaller goes on in a second process. }
  for Turn := 1 to 120 do
    if RegKeyExists(HKCU, OldKey) or FileExists(Uninstaller) then
      Sleep(500);
  if FileExists(Uninstaller) then
    Result := 'ZEROo PDF Agent, versi lama aplikasi ini, belum bisa dicopot. Tutup aplikasinya, lalu jalankan pemasang ini lagi.';
end;

{ R14: the data is only deleted when the user says so. A silent uninstall keeps it. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Data: String;
begin
  if CurUninstallStep <> usPostUninstall then
    Exit;
  Data := ExpandConstant('{localappdata}\ZIKer');
  if DirExists(Data) and (SuppressibleMsgBox(
    'Hapus juga pengaturan dan log audit ZIKer?' + #13#10#13#10 +
    'Dokumen Anda tidak ikut terhapus.' + #13#10 + Data,
    mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES) then
    DelTree(Data, True, True, True);
end;
