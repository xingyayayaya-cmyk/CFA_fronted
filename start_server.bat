@echo off
chcp 65001 >nul
REM ============================================================
REM  CFA 金融宝典 - Windows 一键启动器
REM  双击此文件启动服务器并自动打开浏览器。
REM ============================================================
cd /d "%~dp0"

set "PROJECT_DIR=%~dp0"
set "VENV_PY=%PROJECT_DIR%.venv\Scripts\python.exe"
set "VENV_PIP=%PROJECT_DIR%.venv\Scripts\pip.exe"
set "VENV_UVICORN=%PROJECT_DIR%.venv\Scripts\uvicorn.exe"

echo =========================================
echo   CFA 金融宝典 启动器
echo =========================================
echo.

REM ---- 检查是否已有可用的虚拟环境 ----
if not exist "%VENV_PY%" (
    echo [首次启动] 未检测到 .venv，正在创建虚拟环境...
    python -m venv .venv
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败。请确认系统已安装 Python 3.10-3.12，并已加入 PATH。
        echo 安装地址：https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

REM ---- 安装/检查依赖 ----
if not exist "%VENV_UVICORN%" (
    echo [首次启动] 正在安装依赖，请稍候（约 1-3 分钟）...
    "%VENV_PIP%" install -r requirements.txt
    if errorlevel 1 (
        echo [错误] 安装依赖失败。
        pause
        exit /b 1
    )
)

REM ---- 生成示例题库（若还没有）----
if not exist "data\questions\level1.jsonl" (
    echo [首次启动] 正在生成示例题库...
    "%VENV_PY%" ai\seed_mock_data.py
    if errorlevel 1 (
        echo [警告] 生成示例题库失败，继续尝试启动...
    )
)

echo.
echo 正在启动 CFA 服务器：http://localhost:8000

REM ---- 在新窗口启动 uvicorn（保持运行）----
start "CFA Server" cmd /k "cd /d ""%PROJECT_DIR%"" && call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

echo.
echo 等待服务器启动...
timeout /t 4 /nobreak >nul

REM ---- 打开浏览器 ----
start "" "http://localhost:8000/launch.html"

echo.
echo =========================================
echo   启动完成！浏览器应已打开。
echo   如果浏览器没弹出，请手动访问：
echo   http://localhost:8000/launch.html
echo.
echo   保持上面的 "CFA Server" 黑窗口开着，网站才能访问。
echo   关闭 "CFA Server" 窗口即可停止服务。
echo =========================================
pause
