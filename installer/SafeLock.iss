; SafeLock 安装程序 —— Inno Setup 脚本
;
; 编译：
;   "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer\SafeLock.iss
; 产物：
;   installer\output\SafeLock-Setup-<版本>.exe
;
; ★ 装到当前用户目录，不要管理员权限。
;
;   PrivilegesRequired=lowest 的理由不是图省事：装进 Program Files 需要
;   提权，而提权安装会让程序以管理员身份被写入、却仍以普通用户身份运行 ——
;   随后它往自己目录里写配置时会被拒绝。这正是这个程序原来那个 bug
;   的近亲：写不进去而不报错，或者报错但没人看见。
;
;   配置本来就在 %APPDATA% 下，跟安装位置无关，所以装哪儿都不影响。

#define AppName "SafeLock"
#define AppNameCN "SafeLock 安全锁屏"
#define AppVersion "1.1.0"
#define AppPublisher "Lukeclaw"
#define AppExe "SafeLock.exe"

[Setup]
AppId={{8F3C1A62-5B7E-4D19-9C24-3E8A7B6D4F10}
AppName={#AppNameCN}
AppVersion={#AppVersion}
AppVerName={#AppNameCN} {#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=no
OutputDir=output
OutputBaseFilename=SafeLock-Setup-{#AppVersion}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\icon.ico
UninstallDisplayName={#AppNameCN}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "chinese"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
chinese.CreateDesktopIcon=创建桌面快捷方式
chinese.LaunchApp=立即运行 SafeLock
chinese.ConfigNote=你的密码保存在 %APPDATA%\SafeLock\config.json，与安装位置无关 —— 升级或重装都不会丢。

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "SafeLock.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "icon.ico";     DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppNameCN}";           Filename: "{app}\{#AppExe}"; IconFilename: "{app}\icon.ico"
Name: "{group}\卸载 {#AppNameCN}";      Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}";       Filename: "{app}\{#AppExe}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; ★ 卸载前先结束进程。
;
;   不结束的话，exe 正在运行，卸载程序删不掉它 —— 而 Inno Setup 会
;   安静地把它标记为「重启后删除」，然后报告卸载成功。
;   使用者以为卸干净了，托盘里那个图标还在。
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM {#AppExe}"; Flags: runhidden; RunOnceId: "KillSafeLock"

[Code]
// ★ 卸载时**不删**配置目录。
//
//   %APPDATA%\SafeLock\config.json 里是使用者自己设的密码。
//   卸载一个工具不该顺手清掉它 —— 重装之后密码还在，是正确的行为；
//   真要清掉，那是一个需要使用者明确决定的动作，不该由卸载程序代劳。
//
//   这里只在卸载结束时告诉他配置还在哪儿。
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  CfgDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    CfgDir := ExpandConstant('{userappdata}\SafeLock');
    if DirExists(CfgDir) then
      MsgBox('SafeLock 已卸载。' + #13#10 + #13#10 +
             '你的密码配置仍保留在：' + #13#10 + CfgDir + #13#10 + #13#10 +
             '重装后密码还在。确实不再需要的话，手工删掉那个文件夹即可。',
             mbInformation, MB_OK);
  end;
end;

// 安装前若程序正在运行，先提醒 —— 否则复制会因文件被占用而失败，
// 而报错是「拒绝访问」，看不出是自己开着。
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Result := '';
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM {#AppExe}',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;
