#!/usr/bin/env python3
"""
生产环境启动脚本
使用Gunicorn WSGI服务器运行Flask应用
"""
import os
import sys

# 确保必要的目录存在
os.makedirs('templates', exist_ok=True)
os.makedirs('static', exist_ok=True)

# 设置环境变量
os.environ['FLASK_ENV'] = 'production'

if __name__ == '__main__':
    # 生产环境配置
    # workers: 工作进程数，建议 2-4 * CPU核心数，30并发用户建议4-8个
    # threads: 每个worker的线程数，2-4个线程
    # bind: 绑定地址和端口
    # timeout: 请求超时时间（秒）
    # accesslog: 访问日志
    # errorlog: 错误日志
    # loglevel: 日志级别
    
    print("=" * 60)
    print("启动 Jira数据管理系统 - 生产环境")
    print("=" * 60)
    print(f"工作进程: 4")
    print(f"每进程线程: 2")
    print(f"监听地址: 0.0.0.0:5000")
    print(f"预计可支持: 30+ 并发用户")
    print(f"访问地址: http://服务器IP:5000")
    print("=" * 60)
    
    os.system(
        'gunicorn '
        '--workers 4 '              # 4个工作进程
        '--threads 2 '              # 每个进程2个线程
        '--bind 0.0.0.0:5000 '      # 监听所有网络接口
        '--timeout 120 '            # 120秒超时（Jira查询可能较慢）
        '--access-logfile logs/access.log '   # 访问日志
        '--error-logfile logs/error.log '     # 错误日志
        '--log-level info '         # 日志级别
        '--worker-class gthread '   # 使用线程worker
        'app:app'                   # Flask应用
    )
