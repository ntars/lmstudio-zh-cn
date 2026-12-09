@echo off
chcp 65001 >nul 2>&1
setlocal

rem ============================================================
rem  LM Studio 简体中文界面补丁 — Windows 一键运行
rem  双击本文件即可
rem ============================================================

set "HERE=%~dp0"
cd /d "%HERE%"

echo.
echo  LM Studio 简体中文界面补丁 — 安装程序
echo.

rem --- 查找 Python ---
set "PY="
where python >nul 2>&1 && set "PY=python"
if not defined PY ( where python3 >nul 2>&1 && set "PY=python3" )
if not defined PY ( where py >nul 2>&1 && set "PY=py" )

if not defined PY (
    echo  [错误] 未找到 Python。
    echo.
    echo  请先安装 Python 3.8 或更高版本：
    echo    https://www.python.org/downloads/
    echo.
    echo  安装时请务必勾选 "Add Python to PATH"。
    echo.
    pause
    exit /b 1
)

rem --- 校验版本 ---
%PY% -c "import sys;sys.exit(0 if sys.version_info>=(3,8) else 1)" >nul 2>&1
if errorlevel 1 (
    echo  [错误] Python 版本过低，需要 3.8 或更高。
    %PY% --version
    echo.
    pause
    exit /b 1
)

rem --- 检查 Node ---
where node >nul 2>&1
if errorlevel 1 (
    echo  [提示] 未找到 Node.js，将跳过语法校验。
    echo         建议安装：https://nodejs.org/
    echo.
)

rem --- 提示退出应用 ---
tasklist /fi "imagename eq LM Studio.exe" 2>nul | find /i "LM Studio.exe" >nul
if not errorlevel 1 (
    echo  [提示] LM Studio 正在运行。
    echo         请完全退出 LM Studio（包括系统托盘图标）后继续。
    echo.
    pause
)

rem --- 执行 ---
echo.
%PY% "%HERE%patch.py" %*

echo.
echo  完成。按任意键关闭此窗口。
pause >nul