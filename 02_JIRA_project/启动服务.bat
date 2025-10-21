@echo off
chcp 65001 >nul
title Jira数据管理系统

echo ==========================================
echo   Jira数据管理系统 - 启动中...
echo ==========================================
echo.

cd /d %~dp0

echo [1/3] 激活虚拟环境...
call venv\Scripts\activate.bat

echo [2/3] 检查依赖...
python --version
echo.

echo [3/3] 启动服务...
echo.
echo ==========================================
echo   服务启动成功！
echo ==========================================
echo.
echo 访问地址: http://localhost:5000
echo 按 Ctrl+C 可停止服务
echo ==========================================
echo.

python run_production.py

pause
