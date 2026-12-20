; NovaMind Windows 11 Installer Script (Inno Setup 6)
; Build with: ISCC.exe installer\NovaMind.iss

#define MyAppName "NovaMind"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "NovaMind"
#define MyAppExeName "NovaMind.exe"
#define MyAppTagline "Your Personal AI. Your Private Intelligence."

[Setup]
AppId={{8D6E6B7B-9E3A-4C9A-A52C-1D7B732A91E0}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppComments={#MyAppTagline}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename=NovaMind-Setup-{#MyAppVersion}
SetupIconFile=..\assets\branding\novamind.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\NovaMind\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\branding\novamind.ico"; Comment: "{#MyAppTagline}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\branding\novamind.ico"; Comment: "{#MyAppTagline}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
// Preserve user data (%LOCALAPPDATA%\NovaMind) on uninstall unless the user explicitly opts to remove it.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  UserDataPath: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    UserDataPath := ExpandConstant('{localappdata}\NovaMind');
    if DirExists(UserDataPath) then
    begin
      if MsgBox('Do you want to delete your local NovaMind data (conversations, settings, memory, knowledge, and logs)?' + #13#10 + #13#10 + UserDataPath + #13#10 + #13#10 + 'Choose No to preserve your data for future installations.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      begin
        DelTree(UserDataPath, True, True, True);
      end;
    end;
  end;
end;
