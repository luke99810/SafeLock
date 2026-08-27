@echo off
chcp 65001 >nul
setlocal
title 卸载 SafeLock

REM ★ 文件名里没有空格，是有意的。
REM   带空格时，`cmd /c 卸载 SafeLock.cmd` 会被拆成
REM   「命令 卸载」+「参数 SafeLock.cmd」—— 双击没问题，
REM   但任何脚本化调用都会失败，而报错是「不是内部或外部命令」。

set "APPID=SafeLock"
set "TARGET=%LOCALAPPDATA%\Programs\SafeLock"
set "CFG=%APPDATA%\SafeLock"

REM ─── 先把自己搬到 TEMP 再干活 ───────────────────────────────
REM
REM ★ 本脚本就装在 %TARGET% 里，Windows 会占住正在执行的批处理文件，
REM   于是它删不掉自己所在的目录。
REM
REM   第一版的做法是「用 echo 生成一个延迟执行的临时脚本」——
REM   那串 echo 里的 ^> 转义在重定向上下文里没生效，临时脚本压根没生成，
REM   而卸载程序照样打印「卸载完成」。装程序的目录原封不动留在那儿。
REM
REM   现在改成标准做法：复制自身到 TEMP，带 --from-temp 重新执行。
REM   TEMP 里那份跑的时候，安装目录没有任何句柄占用，可以直接删干净。

if /I not "%~1"=="--from-temp" call :relaunch

echo ============================================================
echo   卸载 SafeLock
echo ============================================================
echo.
echo   会删除：
echo     %TARGET%
echo     桌面与开始菜单的快捷方式
echo     「应用和功能」里的注册项
echo.
echo   不会删除：
echo     %CFG%
echo     ^(你的密码存在那里。留着的话，重装后密码还在。^)
echo.
echo   按任意键继续卸载，或关掉此窗口取消。
pause >nul
echo.

tasklist /FI "IMAGENAME eq SafeLock.exe" 2>nul | find /I "SafeLock.exe" >nul
if not errorlevel 1 (
  echo [1/4] 结束正在运行的 SafeLock…
  taskkill /F /IM SafeLock.exe >nul 2>nul
  timeout /t 2 /nobreak >nul
) else (
  echo [1/4] SafeLock 未在运行。
)

echo [2/4] 删除快捷方式…
if exist "%TARGET%\shortcuts.vbs" (
  cscript //nologo "%TARGET%\shortcuts.vbs" --remove
) else (
  del /F /Q "%USERPROFILE%\Desktop\SafeLock.lnk" >nul 2>nul
  del /F /Q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\SafeLock.lnk" >nul 2>nul
)

echo [3/4] 清除注册项…
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\%APPID%" /f >nul 2>nul

echo [4/4] 删除程序文件…
rd /S /Q "%TARGET%" >nul 2>nul

echo.
echo ============================================================
if exist "%TARGET%" (
  REM ★ 校验，不是假设。删不掉时要说清楚还剩什么 ——
  REM   报「卸载完成」而目录还在，比报失败更糟。
  echo   卸载基本完成，但程序文件没能删除：
  echo     %TARGET%
  echo   通常是有文件正被占用。手工删掉那个文件夹即可。
) else (
  echo   卸载完成
)
echo ============================================================
echo.
echo   配置仍保留在：%CFG%
echo   确实不再需要的话，手工删掉那个文件夹即可。
echo.
pause
exit /b 0


:relaunch
REM 复制成功就交给 TEMP 里那份；失败则就地执行 ——
REM 那样程序文件删不掉，但快捷方式与注册项仍会被清掉，
REM 且结尾会明确告诉使用者还剩什么要手工删。
set "SELF=%TEMP%\safelock-uninstall.cmd"
copy /Y "%~f0" "%SELF%" >nul 2>nul
if exist "%SELF%" (
  start "" cmd /c ""%SELF%" --from-temp"
  exit
)
goto :eof
