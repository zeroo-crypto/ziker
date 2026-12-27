; Inno Setup configuration. packaging/build.ps1 gives the version number (ISCC /DVersion=...).
; Installs for the current user, so no administrator is needed.

#ifndef Version
  #error Jalankan packaging\build.ps1, yang mengisi nomor versinya
#endif
#define Name "ZEROo PDF Agent"

[Setup]
; Never change AppId: Windows uses it to recognize an earlier version.
AppId={{7B0C4D2E-5B7E-4C1B-9C55-2F0F6A3D81E4}
AppName={#Name}
AppVersion={#Version}
AppVerName={#Name} {#Version}
AppPublisher=ZEROo
VersionInfoVersion={#Version}
DefaultDirName={autopf}\{#Name}
DisableDirPage=auto
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
AppMutex=ZEROo.PDFAgent
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#Name}.exe
UninstallDisplayName={#Name}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
OutputDir=..\dist
OutputBaseFilename=ZEROo-PDF-Agent-{#Version}-setup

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

[Run]
Filename: "{app}\{#Name}.exe"; Description: "Buka {#Name}"; Flags: nowait postinstall skipifsilent

[Code]
{ R14: the data is only deleted when the user says so. A silent uninstall keeps it. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Data: String;
begin
  if CurUninstallStep <> usPostUninstall then
    Exit;
  Data := ExpandConstant('{localappdata}\ZEROo\PDFAgent');
  if DirExists(Data) and (SuppressibleMsgBox(
    'Hapus juga pengaturan dan log audit PDF Agent?' + #13#10#13#10 +
    'Dokumen Anda tidak ikut terhapus.' + #13#10 + Data,
    mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES) then
  begin
    DelTree(Data, True, True, True);
    RemoveDir(ExtractFileDir(Data));
  end;
end;
