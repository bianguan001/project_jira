# Jira数据管理系统 - 打包上传脚本
# 用于Windows PowerShell

Write-Host "=" -ForegroundColor Green -NoNewline; Write-Host ("=" * 59) -ForegroundColor Green
Write-Host " Jira数据管理系统 - 打包脚本" -ForegroundColor Cyan
Write-Host "=" -ForegroundColor Green -NoNewline; Write-Host ("=" * 59) -ForegroundColor Green

# 定义要排除的文件和目录
$excludeItems = @(
    '__pycache__',
    '.qoder',
    '*.pyc',
    '*.pyo',
    '.git',
    '.gitignore',
    '.vscode',
    '*.log',
    'nohup.log',
    '*.db-shm',
    '*.db-wal',
    'venv'
)

# 创建临时目录
$tempDir = "jira-management-deploy"
Write-Host "`n[1/4] 创建临时目录: $tempDir" -ForegroundColor Yellow

if (Test-Path $tempDir) {
    Remove-Item -Recurse -Force $tempDir
}
New-Item -ItemType Directory -Path $tempDir | Out-Null

# 复制需要的文件
Write-Host "[2/4] 复制文件..." -ForegroundColor Yellow

$items = @(
    'app.py',
    'models.py',
    'jira_service.py',
    'cvte_jira_demo.py',
    'requirements.txt',
    'run_production.py',
    'start.sh',
    'deploy.sh',
    'deploy.ps1',
    '启动服务.bat',
    'jira-management.service',
    'database.db',
    '.gitignore',
    'README.md',
    'templates',
    'static',
    'docs'
)

foreach ($item in $items) {
    if (Test-Path $item) {
        Write-Host "  复制: $item" -ForegroundColor Gray
        Copy-Item -Path $item -Destination $tempDir -Recurse -Force
    }
}

# 清理复制目录中的缓存文件
Write-Host "[3/4] 清理缓存文件..." -ForegroundColor Yellow
Get-ChildItem -Path $tempDir -Recurse -Include $excludeItems | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# 创建压缩包
Write-Host "[4/4] 创建压缩包..." -ForegroundColor Yellow
$zipFile = "jira-management-deploy.zip"

if (Test-Path $zipFile) {
    Remove-Item -Force $zipFile
}

Compress-Archive -Path "$tempDir\*" -DestinationPath $zipFile -Force

# 清理临时目录
Remove-Item -Recurse -Force $tempDir

# 完成
Write-Host "`n" -NoNewline
Write-Host "=" -ForegroundColor Green -NoNewline; Write-Host ("=" * 59) -ForegroundColor Green
Write-Host " 打包完成!" -ForegroundColor Green
Write-Host "=" -ForegroundColor Green -NoNewline; Write-Host ("=" * 59) -ForegroundColor Green

$fileSize = (Get-Item $zipFile).Length / 1MB
Write-Host "`n压缩包: " -NoNewline -ForegroundColor Cyan
Write-Host $zipFile -ForegroundColor White
Write-Host "大小: " -NoNewline -ForegroundColor Cyan
Write-Host ("{0:N2} MB" -f $fileSize) -ForegroundColor White

Write-Host "`n下一步操作:" -ForegroundColor Yellow
Write-Host "  === Linux服务器 ===" -ForegroundColor Cyan
Write-Host "  1. 使用WinSCP连接到公司服务器" -ForegroundColor Gray
Write-Host "  2. 上传 $zipFile 到服务器 /opt 目录" -ForegroundColor Gray
Write-Host "  3. SSH登录服务器,执行:" -ForegroundColor Gray
Write-Host "     cd /opt" -ForegroundColor White
Write-Host "     unzip $zipFile" -ForegroundColor White
Write-Host "     cd jira-management" -ForegroundColor White
Write-Host "     chmod +x deploy.sh" -ForegroundColor White
Write-Host "     ./deploy.sh" -ForegroundColor White
Write-Host "" 
Write-Host "  === Windows服务器 ===" -ForegroundColor Cyan
Write-Host "  1. 将 $zipFile 上传到服务器" -ForegroundColor Gray
Write-Host "  2. 解压到 C:\jira-management" -ForegroundColor Gray
Write-Host "  3. 右键点击 " -NoNewline -ForegroundColor Gray
Write-Host "deploy.ps1" -NoNewline -ForegroundColor White
Write-Host " → 使用PowerShell运行" -ForegroundColor Gray
Write-Host "  4. 部署完成后，双击 " -NoNewline -ForegroundColor Gray
Write-Host "启动服务.bat" -NoNewline -ForegroundColor White
Write-Host " 即可启动" -ForegroundColor Gray
Write-Host "`n  详细步骤请查看: docs\部署指南-公司内网服务器.md" -ForegroundColor Cyan

Write-Host "`n按任意键退出..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
