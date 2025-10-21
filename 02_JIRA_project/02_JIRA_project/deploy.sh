#!/bin/bash
# Jira数据管理系统 - Linux服务器一键部署脚本
# 适用于: Ubuntu 20.04/22.04, CentOS 7/8

set -e  # 遇到错误立即退出

echo "=========================================="
echo "  Jira数据管理系统 - 自动部署工具"
echo "=========================================="
echo ""

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检测操作系统
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$ID
else
    echo "无法检测操作系统类型"
    exit 1
fi

echo -e "${GREEN}[1/6]${NC} 检测操作系统: $PRETTY_NAME"

# 安装系统依赖
echo -e "${GREEN}[2/6]${NC} 安装系统依赖..."
if [ "$OS" = "ubuntu" ] || [ "$OS" = "debian" ]; then
    sudo apt update
    sudo apt install -y python3 python3-pip python3-venv git curl
elif [ "$OS" = "centos" ] || [ "$OS" = "rhel" ]; then
    sudo yum install -y python3 python3-pip git curl
else
    echo -e "${YELLOW}警告: 未识别的系统，跳过依赖安装${NC}"
fi

# 检查Python版本
echo -e "${GREEN}[3/6]${NC} 检查Python版本..."
PYTHON_VERSION=$(python3 --version | awk '{print $2}')
echo "Python版本: $PYTHON_VERSION"

# 创建虚拟环境
echo -e "${GREEN}[4/6]${NC} 创建Python虚拟环境..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate

# 安装Python依赖
echo -e "${GREEN}[5/6]${NC} 安装Python依赖包..."
pip install --upgrade pip
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 创建必要目录
echo -e "${GREEN}[6/6]${NC} 创建日志目录..."
mkdir -p logs

echo ""
echo "=========================================="
echo -e "${GREEN}✓ 部署完成!${NC}"
echo "=========================================="
echo ""
echo "接下来的步骤:"
echo ""
echo "1. 配置systemd服务 (推荐，开机自启):"
echo "   sudo cp jira-management.service /etc/systemd/system/"
echo "   sudo systemctl daemon-reload"
echo "   sudo systemctl start jira-management"
echo "   sudo systemctl enable jira-management"
echo ""
echo "2. 或者手动启动服务 (测试用):"
echo "   source venv/bin/activate"
echo "   python run_production.py"
echo ""
echo "3. 配置防火墙:"
echo "   Ubuntu: sudo ufw allow 5000/tcp"
echo "   CentOS: sudo firewall-cmd --permanent --add-port=5000/tcp && sudo firewall-cmd --reload"
echo ""
echo "4. 获取服务器IP:"
LOCAL_IP=$(hostname -I | awk '{print $1}')
echo "   本机IP: $LOCAL_IP"
echo ""
echo "5. 访问地址:"
echo -e "   ${GREEN}http://$LOCAL_IP:5000${NC}"
echo ""
echo "=========================================="
