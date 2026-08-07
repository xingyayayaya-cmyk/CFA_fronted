# ============================================================
#  CFA 金融宝典 - PowerShell 一键启动器
#  双击此文件或在 PowerShell 中执行 .\start_server.ps1 启动。
#  若系统提示“无法加载脚本”，请以管理员身份运行：
#    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
# ============================================================
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPy     = Join-Path $ProjectDir ".venv\Scripts\python.exe"
$VenvPip    = Join-Path $ProjectDir ".venv\Scripts\pip.exe"
$UvicornExe = Join-Path $ProjectDir ".venv\Scripts\uvicorn.exe"

Write-Host "========================================="
Write-Host "  CFA 金融宝典 启动器"
Write-Host "========================================="

# 检查虚拟环境
if (-not (Test-Path $VenvPy)) {
    Write-Host "[首次启动] 正在创建虚拟环境..."
    & python -m venv (Join-Path $ProjectDir ".venv")
    if ($LASTEXITCODE -ne 0) {
        Write-Error "创建虚拟环境失败。请确认系统已安装 Python 3.10-3.12 并已加入 PATH。"
        Read-Host "按回车退出"
        exit 1
    }
}

# 安装依赖
if (-not (Test-Path $UvicornExe)) {
    Write-Host "[首次启动] 正在安装依赖，请稍候（约 1-3 分钟）..."
    & $VenvPip install -r (Join-Path $ProjectDir "requirements.txt")
    if ($LASTEXITCODE -ne 0) {
        Write-Error "安装依赖失败。"
        Read-Host "按回车退出"
        exit 1
    }
}

# 生成示例题库
$Level1File = Join-Path $ProjectDir "data\questions\level1.jsonl"
if (-not (Test-Path $Level1File)) {
    Write-Host "[首次启动] 正在生成示例题库..."
    & $VenvPy (Join-Path $ProjectDir "ai\seed_mock_data.py")
}

Write-Host "正在启动 CFA 服务器：http://localhost:8000"

# 在新窗口启动 uvicorn（保留日志窗口，方便 Ctrl+C 停止）
$Cmd = "cd /d `"$ProjectDir`" && call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
Start-Process cmd.exe -ArgumentList "/k", $Cmd

# 等待并轮询健康接口
Write-Host "等待服务器启动..."
$Ready = $false
for ($i = 0; $i -lt 8; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        if ($r.StatusCode -eq 200) { $Ready = $true; break }
    } catch { }
}

if ($Ready) {
    Start-Process "http://localhost:8000/launch.html"
    Write-Host "启动完成，浏览器已打开。保持服务器窗口运行即可。"
} else {
    Write-Host "服务器可能还在启动中，请稍后手动打开：http://localhost:8000/launch.html"
}

Write-Host "按回车关闭此窗口（不会关闭服务器）。"
Read-Host
