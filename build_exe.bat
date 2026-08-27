@echo off
chcp 65001 >nul
echo ====================================
echo   SafeLock 打包
echo ====================================
echo.

REM ★ 用 spec 文件，不用命令行参数。
REM   spec 里带着两样命令行给不了的东西：assets 的打包规则，
REM   以及排除 numpy/MKL 的清单 —— 少了后者，打出来的 exe 是 248 MB
REM   而不是 16 MB（Anaconda 环境下 Pillow 的 hook 会把整套 MKL 拖进来）。

pip install pyinstaller pystray Pillow -q

python -m PyInstaller --clean --noconfirm SafeLock.spec
if errorlevel 1 (
  echo.
  echo [错误] 打包失败，看上面的输出。
  pause
  exit /b 1
)

echo.
echo 打包完成：dist\SafeLock.exe
echo.
echo 下一步：把 dist\SafeLock.exe 和 assets\icon.ico 复制到 installer\ 下，
echo         然后运行 installer\安装SafeLock.cmd 安装。
echo.
pause
