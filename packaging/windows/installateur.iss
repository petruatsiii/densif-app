; Inno Setup : installateur Windows (.exe). Construit par .github/workflows/publication.yml.
; Version passée en ligne de commande : ISCC /DVersion=0.1.0 installateur.iss
#ifndef Version
  #define Version "0.0.0"
#endif
[Setup]
AppId={{6E0B9B5C-5D0B-4C61-9C3D-DE45A1F0C0A1}
AppName=Densification du peuplier
AppVersion={#Version}
AppPublisher=TFE UCLouvain
DefaultDirName={autopf}\DensifApp
DefaultGroupName=Densification du peuplier
OutputDir=..\..\dist
OutputBaseFilename=DensifApp-{#Version}-windows-installateur
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "bureau"; Description: "Créer un raccourci sur le bureau"; Flags: unchecked

[Files]
Source: "..\..\dist\DensifApp\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Densification du peuplier"; Filename: "{app}\DensifApp.exe"
Name: "{autodesktop}\Densification du peuplier"; Filename: "{app}\DensifApp.exe"; Tasks: bureau

[Run]
Filename: "{app}\DensifApp.exe"; Description: "Lancer l'application"; Flags: nowait postinstall skipifsilent
