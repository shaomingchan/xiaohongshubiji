; RedInk Inno Setup 安装脚本
; 编译: ISCC.exe redink_setup.iss

#define MyAppName "RedInk 红墨"
#define MyAppVersion "1.4.2"
#define MyAppPublisher "Histone"
#define MyAppURL "https://github.com/HisMax/RedInk"
#define MyAppExeName "RedInk.exe"

[Setup]
; 安装程序基本信息
AppId={{B4B6E7B5-7F4A-4B8D-9C5A-2E1B8F3A4D5C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=output
OutputBaseFilename=RedInk-Setup-{#MyAppVersion}
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "cm:CreateDesktopIcon"; GroupDescription: "cm:AdditionalIcons"; Flags: unchecked
Name: "quicklaunchicon"; Description: "cm:CreateQuickLaunchIcon"; GroupDescription: "cm:AdditionalIcons"; Flags: unchecked

[Files]
Source: "dist\RedInk.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\*.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "text_providers.yaml.example"; DestDir: "{app}"; Flags: ignoreversion
Source: "image_providers.yaml.example"; DestDir: "{app}"; Flags: ignoreversion
; 注意：如果添加了其他资源文件，这里要一并包含进去

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; WorkingDir: "{app}"
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: quicklaunchicon; WorkingDir: "{app}"

[Run]
; 安装完成后启动程序
Filename: "{app}\{#MyAppExeName}"; Parameters: "--tray"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&')}}"; Flags: nowait runasoriginaluser unchecked

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
Type: files; Name: "{app}\*.log"
Type: dirs; Name: "{app}\history"
Type: dirs; Name: "{app}\output"
