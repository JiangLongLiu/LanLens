#!/usr/bin/env python3
"""上传镜像文件到 RK3566"""

import csv
import paramiko
from scp import SCPClient
from pathlib import Path
import sys

# 配置
PASSWORD_CSV = Path(r"E:\Qoder_workspace\LanLens\docs\rk3566-oect-4-fnOS-deploy\password.csv")
TAR_FILE = Path(r"E:\Qoder_workspace\LanLens\docs\rk3566-oect-4-fnOS-deploy\lanlens_rk3566-postgres.tar")
REMOTE_PATH = "/vol1/docker/mycontainers/lanLens/"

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
    
    print(f"上传文件: {TAR_FILE.name}")
    print(f"文件大小: {TAR_FILE.stat().st_size / 1024 / 1024:.2f} MB")
    
    with SCPClient(ssh.get_transport(), progress=_progress) as scp:
        scp.put(str(TAR_FILE), REMOTE_PATH + TAR_FILE.name)
    
    print("\n上传完成!")
    ssh.close()

def _progress(filename, size, sent):
    percent = (sent / size) * 100 if size > 0 else 0
    sys.stdout.write(f"\r传输进度: {percent:.1f}% ({sent/1024/1024:.2f}/{size/1024/1024:.2f} MB)")
    sys.stdout.flush()

if __name__ == "__main__":
    upload_file()