# Jira数据管理系统 - Windows服务器部署脚本
# 使用方法: 右键点击 → 使用PowerShell运行

Write-Host "==========================================" -ForegroundColor Green
Write-Host "  Jira数据管理系统 - Windows自动部署" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""

# 检查Python安装
Write-Host "[1/5] 检查Python环境..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  √ Python版本: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  × Python未安装!" -ForegroundColor Red
    Write-Host ""
    Write-Host "请先安装Python 3.8或更高版本:" -ForegroundColor Yellow
    Write-Host "  下载地址: https://www.python.org/downloads/windows/" -ForegroundColor Cyan
    Write-Host "  安装时请勾选 'Add Python to PATH'" -ForegroundColor Yellow
    Write-Host ""
    Read-Host "按任意键退出"
    exit
}

# 创建虚拟环境
Write-Host "[2/5] 创建Python虚拟环境..." -ForegroundColor Yellow
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "  √ 虚拟环境创建完成" -ForegroundColor Green
} else {
    Write-Host "  √ 虚拟环境已存在" -ForegroundColor Green
}

# 激活虚拟环境
Write-Host "[3/5] 激活虚拟环境..." -ForegroundColor Yellow
try {
    & .\venv\Scripts\Activate.ps1
    Write-Host "  √ 虚拟环境已激活" -ForegroundColor Green
} catch {
    Write-Host "  × 执行策略限制，正在设置..." -ForegroundColor Yellow
    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
    & .\venv\Scripts\Activate.ps1
    Write-Host "  √ 虚拟环境已激活" -ForegroundColor Green
}

# 安装依赖
Write-Host "[4/5] 安装Python依赖包..." -ForegroundColor Yellow
pip install --upgrade pip
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
Write-Host "  √ 依赖包安装完成" -ForegroundColor Green

# 创建日志目录
Write-Host "[5/5] 创建日志目录..." -ForegroundColor Yellow
if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Path "logs" | Out-Null
}
Write-Host "  √ 日志目录创建完成" -ForegroundColor Green

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "  ✓ 部署完成!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""

# 获取本机IP
$localIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.IPAddress -like "192.168.*" -or $_.IPAddress -like "10.*"}).IPAddress | Select-Object -First 1

Write-Host "接下来的步骤:" -ForegroundColor Cyan
Write-Host ""
Write-Host "方法一: 手动启动 (测试用)" -ForegroundColor Yellow
Write-Host "  1. 双击运行: " -NoNewline
Write-Host "启动服务.bat" -ForegroundColor White
Write-Host ""
Write-Host "方法二: 配置Windows服务 (推荐)" -ForegroundColor Yellow
Write-Host "  1. 下载NSSM: https://nssm.cc/download" -ForegroundColor Cyan
Write-Host "  2. 解压到 C:\nssm" -ForegroundColor White
Write-Host "  3. 以管理员身份运行PowerShell，执行:" -ForegroundColor White
Write-Host "     cd C:\nssm" -ForegroundColor Gray
Write-Host "     .\nssm.exe install JiraManagement" -ForegroundColor Gray
Write-Host "  4. 在弹出窗口中配置:" -ForegroundColor White
Write-Host "     Path: " -NoNewline -ForegroundColor Gray
Write-Host "$PWD\venv\Scripts\python.exe" -ForegroundColor White
Write-Host "     Startup directory: " -NoNewline -ForegroundColor Gray
Write-Host "$PWD" -ForegroundColor White
Write-Host "     Arguments: " -NoNewline -ForegroundColor Gray
Write-Host "run_production.py" -ForegroundColor White
Write-Host ""
Write-Host "配置防火墙 (以管理员身份运行):" -ForegroundColor Yellow
Write-Host "  New-NetFirewallRule -DisplayName 'Jira Management' -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow" -ForegroundColor Gray
Write-Host ""
Write-Host "访问地址:" -ForegroundColor Yellow
if ($localIP) {
    Write-Host "  http://$localIP:5000" -ForegroundColor Green
} else {
    Write-Host "  http://服务器IP:5000" -ForegroundColor Green
}
Write-Host ""
Write-Host "详细部署文档请查看:" -ForegroundColor Cyan
Write-Host "  docs\部署指南-公司内网服务器.md" -ForegroundColor White
Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "按任意键退出..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
