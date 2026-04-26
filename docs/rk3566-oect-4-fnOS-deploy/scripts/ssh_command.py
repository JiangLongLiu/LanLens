#!/usr/bin/env python3
"""
SSH命令执行工具 - 无人值守版本
自动从password.csv读取凭据并执行远程命令
"""

import os
import csv
import sys
import paramiko
from pathlib import Path

# 配置路径
DEPLOY_DIR = Path(r"E:\Qoder_workspace\LanLens\docs\rk3566-oect-4-fnOS-deploy")
PASSWORD_CSV = DEPLOY_DIR / "password.csv"

def load_credentials():
    """从CSV文件加载凭据"""
    try:
        with open(PASSWORD_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                return {
                    'ip': row['IP地址'],
                    'username': row['用户名'],
                    'password': row['密码'],
                    'port': int(row['SSH端口']),
                    'comment': row['备注']
                }
    except Exception as e:
        print(f"加载凭据失败: {e}")
        sys.exit(1)

def execute_ssh_command(command):
    """执行SSH命令（无人值守）"""
    credentials = load_credentials()
    
    try:
        # 创建SSH客户端
        ssh_client = paramiko.SSHClient()
        ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        # 连接远程主机
        print(f"连接到 {credentials['ip']}...")
        ssh_client.connect(
            hostname=credentials['ip'],
            port=credentials['port'],
            username=credentials['username'],
            password=credentials['password']
        )
        print("连接成功!")
        
        # 执行命令
        print(f"执行命令: {command}")
        stdin, stdout, stderr = ssh_client.exec_command(command)
        
        # 获取输出
        exit_status = stdout.channel.recv_exit_status()
        output = stdout.read().decode('utf-8')
        error = stderr.read().decode('utf-8')
        
        # 显示输出
        if output:
            print("命令输出:")
            print(output)
        
        if error:
            print("错误输出:")
            print(error)
        
        # 关闭连接
        ssh_client.close()
        print("连接已关闭")
        
        return exit_status == 0
        
    except Exception as e:
        print(f"执行命令失败: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python ssh_command.py <command>")
        print("示例: python ssh_command.py \"docker compose -f /vol1/docker/mycontainers/lanLens/docker-compose.yml ps\"")
        sys.exit(1)
    
    command = sys.argv[1]
    success = execute_ssh_command(command)
    sys.exit(0 if success else 1)