@echo off
REM ============================================================
REM  Satellite-To-Ground Link Budget —— PyInstaller 打包脚本（使用项目 .venv）
REM  产物：dist\SatLinkBudget.exe（单文件、无控制台窗口）
REM ============================================================
setlocal
cd /d "%~dp0"

set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo [错误] 未找到项目虚拟环境：%PY%
    echo 请先创建虚拟环境并安装依赖： python -m venv .venv
    echo   然后： .venv\Scripts\pip install -r requirements.txt
    exit /b 1
)

REM 确保已安装 PyInstaller
"%PY%" -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [信息] 正在安装 PyInstaller ...
    "%PY%" -m pip install pyinstaller
)

REM 清理旧的构建产物
if exist build rmdir /s /q build
if exist dist  rmdir /s /q dist

"%PY%" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --noconsole ^
    --name "SatLinkBudget" ^
    --add-data "config;config" ^
    --hidden-import PySide6.QtCore ^
    --hidden-import PySide6.QtGui ^
    --hidden-import PySide6.QtWidgets ^
    --hidden-import shiboken6 ^
    --hidden-import yaml ^
    --hidden-import requests ^
    --hidden-import markdown2 ^
    --hidden-import cryptography ^
    --hidden-import cryptography.hazmat.primitives.kdf.pbkdf2 ^
    --hidden-import numpy ^
    --collect-submodules PySide6 ^
    --collect-data markdown2 ^
    main.py

echo.
echo [完成] 可执行文件位于 dist\SatLinkBudget.exe
endlocal
