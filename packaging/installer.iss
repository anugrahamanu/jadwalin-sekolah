; Skrip Inno Setup untuk Aplikasi Jadwalin Sekolah (Windows Installer)
#define MyAppName "Jadwalin Sekolah"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Anugh Studio"
#define MyAppExeName "JadwalinSekolah.exe"

[Setup]
AppId={{8D6B2A1E-7F4C-4B91-9A32-5C8E1D4F0B22}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=JadwalinSekolah_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
SetupIconFile=jadwal_icon.ico

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Buat ikon pintasan (shortcut) di Desktop"; GroupDescription: "Ikon Tambahan:"

[Files]
Source: "..\dist\JadwalinSekolah.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Jalankan {#MyAppName} sekarang"; Flags: nowait postinstall skipifsilent
