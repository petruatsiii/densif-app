; Inno Setup : installateur Windows (.exe) de densif v6. Construit par .github/workflows/publication.yml à partir
; de l'installation CMake (cmake --install, qui lance windeployqt) dans dist\densif.
; Version passée en ligne de commande : ISCC /DVersion=2.0.0 installateur.iss
#ifndef Version
  #define Version "0.0.0"
#endif
[Setup]
AppId={{6E0B9B5C-5D0B-4C61-9C3D-DE45A1F0C0A1}
AppName=densif — densification du peuplier
AppVersion={#Version}
AppPublisher=TFE UCLouvain
DefaultDirName={autopf}\densif
DefaultGroupName=densif
OutputDir=..\..\dist
OutputBaseFilename=densif-{#Version}-windows-installateur
SetupIconFile=..\..\application6\ressources\densif.ico
UninstallDisplayIcon={app}\bin\densif.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "bureau"; Description: "Créer un raccourci sur le bureau"; Flags: unchecked

[Files]
Source: "..\..\dist\densif\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\densif"; Filename: "{app}\bin\densif.exe"
Name: "{autodesktop}\densif"; Filename: "{app}\bin\densif.exe"; Tasks: bureau

[Run]
Filename: "{app}\bin\densif.exe"; Description: "Lancer densif"; Flags: nowait postinstall skipifsilent
