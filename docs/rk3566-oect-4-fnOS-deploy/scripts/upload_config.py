#!/usr/bin/env python3
"""上传配置文件到 RK3566"""

import csv
import paramiko
from scp import SCPClient
from pathlib import Path

# 配置
PASSWORD_CSV = Path(r"E:\Qoder_workspace\LanLens\docs\rk3566-oect-4-fnOS-deploy\password.csv")
COMPOSE_FILE = Path(r"E:\Qoder_workspace\LanLens\docs\rk3566-oect-4-fnOS-deploy\configs\docker-compose.yml")
REMOTE_PATH = "/vol1/docker/mycontainers/lanLens/docker-compose.yml"

def load_credentials():
    with open(PASSWORD_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            return {
                'ip': row['IP地址'],
                'username': row['用户名'],
                'password': row['密码'],
                'port': int(row['SSH端口'])
            }

def upload_file():
    creds = load_credentials()
    
    print(f"连接到 {creds['ip']}...")
    
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(creds['ip'], creds['port'], creds['username'], creds['password'])
    
    print(f"上传文件: {COMPOSE_FILE.name}")
    
    with SCPClient(ssh.get_transport()) as scp:
        scp.put(str(COMPOSE_FILE), REMOTE_PATH)
    
    print("上传完成!")
    ssh.close()

if __name__ == "__main__":
    upload_file()