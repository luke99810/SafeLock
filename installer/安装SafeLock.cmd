@echo off
chcp 65001 >nul
setlocal
title SafeLock 安装程序

REM ★ 文件名里没有空格，是有意的。
REM   带空格时，`cmd /c 安装 SafeLock.cmd /S` 会被拆成
REM   「命令 安装」+「参数 SafeLock.cmd」+「参数 /S」——
REM   双击没问题，但任何脚本化调用都会失败，
REM   而报错是「不是内部或外部命令」，看不出是空格导致的。

set "APPID=SafeLock"
set "DISPLAY=SafeLock 安全锁屏"
set "VERSION=1.1.0"
set "TARGET=%LOCALAPPDATA%\Programs\SafeLock"
set "SRC=%~dp0"

REM ---- 静默安装 --------------------------------------------
REM   安装 SafeLock.cmd /S    不询问、不暂停、装完不自动启动
REM
REM ★ 这不只是为了自动化测试：脚本化部署时，一个会停下来等按键的
REM   安装程序会把整条流水线挂住，而挂住的表现是「一直在跑」。
set "SILENT="
if /I "%~1"=="/S" set "SILENT=1"
if /I "%~1"=="--silent" set "SILENT=1"

echo ============================================================
echo   %DISPLAY%  v%VERSION%
echo ============================================================
echo.
echo   安装到：%TARGET%
echo.
echo   会做这几件事：
echo     1. 复制程序文件
echo     2. 创建桌面与开始菜单快捷方式
echo     3. 在「应用和功能」里注册，方便日后卸载
echo.
echo   不会做：不写系统目录、不改注册表启动项、不联网。
echo.
if not defined SILENT (
  echo   按任意键开始，或直接关掉此窗口取消。
  pause >nul
)
echo.

REM ---- 源文件在不在 ------------------------------------------
if not exist "%SRC%SafeLock.exe" (
  echo [错误] 找不到 SafeLock.exe
  echo        它应该和本脚本放在同一个文件夹里。
  echo        当前文件夹：%SRC%
  echo.
  if not defined SILENT pause
  exit /b 1
)

REM ---- 程序正在运行的话先停掉 --------------------------------
REM 不停的话，复制会因为文件被占用而失败，而报错信息是
REM 「拒绝访问」—— 看不出是自己开着。
tasklist /FI "IMAGENAME eq SafeLock.exe" 2>nul | find /I "SafeLock.exe" >nul
if not errorlevel 1 (
  echo [提示] SafeLock 正在运行，先结束它…
  taskkill /F /IM SafeLock.exe >nul 2>nul
  timeout /t 2 /nobreak >nul
)

echo [1/4] 复制程序文件…
if not exist "%TARGET%" mkdir "%TARGET%" >nul 2>nul
copy /Y "%SRC%SafeLock.exe" "%TARGET%\SafeLock.exe" >nul
if errorlevel 1 (
  echo [错误] 复制失败。目标目录可能没有写入权限。
  echo        目标：%TARGET%
  if not defined SILENT pause
  exit /b 1
)
if exist "%SRC%icon.ico" copy /Y "%SRC%icon.ico" "%TARGET%\icon.ico" >nul
if exist "%SRC%卸载SafeLock.cmd" copy /Y "%SRC%卸载SafeLock.cmd" "%TARGET%\卸载SafeLock.cmd" >nul
if exist "%SRC%shortcuts.vbs" copy /Y "%SRC%shortcuts.vbs" "%TARGET%\shortcuts.vbs" >nul

echo [2/4] 创建快捷方式…
set "ICON=%TARGET%\icon.ico"
if not exist "%ICON%" set "ICON=%TARGET%\SafeLock.exe"

REM 快捷方式的创建逻辑放在独立的 .vbs 里。
REM 用 VBScript 而不是 PowerShell：这台机器上从 cmd 启动的 powershell.exe
REM 跑在受限语言模式下，New-Object -ComObject 直接被禁 ——
REM 快捷方式一个都建不出来，而安装程序照样说「完成」。
REM 内联写在 cmd 里同样不行：引号会在 cmd 这一层被吃掉，脚本收到一段
REM 语法错误的脚本、静默失败，而本脚本照样往下走 ——
REM 装完桌面上什么都没有，安装程序却说「安装完成」。这已经发生过一次。
cscript //nologo "%TARGET%\shortcuts.vbs" "%TARGET%" "%ICON%"
if errorlevel 1 (
  echo.
  echo [错误] 快捷方式创建失败，安装中止。
  echo        程序文件已复制到 %TARGET%，可以直接运行那里的 SafeLock.exe。
  echo.
  if not defined SILENT pause
  exit /b 1
)

echo [3/4] 注册到「应用和功能」…
REM 写的是 HKCU（当前用户），不需要管理员权限，卸载时原样删掉。
set "REGKEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\%APPID%"
reg add "%REGKEY%" /v DisplayName     /t REG_SZ /d "%DISPLAY%"           /f >nul
reg add "%REGKEY%" /v DisplayVersion  /t REG_SZ /d "%VERSION%"           /f >nul
reg add "%REGKEY%" /v Publisher       /t REG_SZ /d "Lukeclaw"            /f >nul
reg add "%REGKEY%" /v InstallLocation /t REG_SZ /d "%TARGET%"            /f >nul
reg add "%REGKEY%" /v DisplayIcon     /t REG_SZ /d "%ICON%"              /f >nul
reg add "%REGKEY%" /v UninstallString /t REG_SZ /d "\"%TARGET%\卸载SafeLock.cmd\"" /f >nul
reg add "%REGKEY%" /v NoModify        /t REG_DWORD /d 1                  /f >nul
reg add "%REGKEY%" /v NoRepair        /t REG_DWORD /d 1                  /f >nul

echo [4/4] 完成。
echo.
echo ============================================================
echo   安装完成
echo ============================================================
echo.
echo   程序位置：%TARGET%\SafeLock.exe
echo   配置位置：%APPDATA%\SafeLock\config.json
echo.
echo   默认密码：1234 —— 请在托盘菜单里尽快改掉。
echo.
echo   注意：改完的密码存在上面那个配置目录里，
echo         重装或升级都不会丢。
echo.
if defined SILENT (
  echo   ^(静默模式：未自动启动^)
  exit /b 0
)

echo   按任意键启动 SafeLock，或关掉此窗口稍后再启动。
pause >nul
start "" "%TARGET%\SafeLock.exe"
exit /b 0
