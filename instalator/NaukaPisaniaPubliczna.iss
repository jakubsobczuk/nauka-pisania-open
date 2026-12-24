#ifndef AppVersion
#error "Podaj /DAppVersion z src/wersja_exe.py"
#endif
[Setup]
AppId={{1CC3A83D-77B1-485E-8D4C-32FBB9550BE1}
AppName=Nauka pisania - NVDA (test)
AppVersion={#AppVersion}
AppPublisher=Jakub Sobczuk
DefaultDirName={localappdata}\Programs\NaukaPisaniaPubliczna
DefaultGroupName=Nauka pisania NVDA test
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist-publiczne
OutputBaseFilename=NaukaPisania-Publiczna-TEST-Setup-x64
SetupIconFile=..\assets\NaukaPisania.ico
UninstallDisplayIcon={app}\NaukaPisania.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
[Tasks]
Name: "desktopicon"; Description: "Utwórz skrót na pulpicie"; Flags: unchecked
[Files]
Source: "..\dist-publiczne\NaukaPisania.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist-publiczne\nvdaControllerClient.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist-publiczne\PODRECZNIK.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist-publiczne\CO-NOWEGO.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "zainstalowany.flag"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist-publiczne\licencje\*"; DestDir: "{app}\licencje"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Nauka pisania NVDA test"; Filename: "{app}\NaukaPisania.exe"
Name: "{group}\Podręcznik"; Filename: "{app}\PODRECZNIK.html"
Name: "{autodesktop}\Nauka pisania NVDA test"; Filename: "{app}\NaukaPisania.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\NaukaPisania.exe"; Description: "Uruchom Nauka pisania"; Flags: nowait postinstall skipifsilent
