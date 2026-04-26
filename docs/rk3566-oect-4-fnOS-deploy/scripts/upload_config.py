#!/usr/bin/env python3
"""上传配置文件到 RK3566"""

import csv
import paramiko
from scp import SCPClient
from pathlib import Path

# 配置
PASSWORD_CSV = Path(r"E:\Qoder_workspace\LanLens\docs\rk3566-oect-4-fnOS-deploy\password.csv")
CONFIG_DIR = Path(r"E:\Qoder_workspace\LanLens\docs\rk3566-oect-4-fnOS-deploy\configs")
REMOTE_DIR = "/vol1/docker/mycontainers/lanLens"

FILES_TO_UPLOAD = [
    ("docker-compose.yml", "docker-compose.yml"),
    (".env", ".env"),
]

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

def upload_files():
    creds = load_credentials()
    
    print(f"连接到 {creds['ip']}...")
    
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(creds['ip'], creds['port'], creds['username'], creds['password'])
    
    with SCPClient(ssh.get_transport()) as scp:
        for local_name, remote_name in FILES_TO_UPLOAD:
            local_path = CONFIG_DIR / local_name
            remote_path = f"{REMOTE_DIR}/{remote_name}"
            
            if not local_path.exists():
                print(f"警告: {local_name} 不存在，跳过")
                continue
            
            print(f"上传文件: {local_name}")
            scp.put(str(local_path), remote_path)
    
    print("上传完成!")
    ssh.close()

if __name__ == "__main__":
    upload_files()