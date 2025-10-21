#!/bin/bash
# Jira数据管理系统 - 快速启动脚本

# 创建日志目录
mkdir -p logs

# 检查Python虚拟环境
if [ ! -d "venv" ]; then
    echo "未找到虚拟环境，创建中..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# 启动服务
echo "启动 Jira数据管理系统..."
python3 run_production.py
