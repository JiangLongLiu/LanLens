#!/usr/bin/env python3
"""
RK3566-OECT-4-fnOS 自动化部署脚本
用于将LanLens容器从本地构建并部署到远程RK3566主机
"""

import os
import csv
import subprocess
import paramiko
import scp
import time
import json
import sys
from pathlib import Path
from datetime import datetime

# 配置路径
LOCAL_PROJECT_ROOT = Path(r"E:\Qoder_workspace\LanLens")
DEPLOY_DIR = LOCAL_PROJECT_ROOT / "docs" / "rk3566-oect-4-fnOS-deploy"
PASSWORD_CSV = DEPLOY_DIR / "password.csv"
SCRIPTS_DIR = DEPLOY_DIR / "scripts"
CONFIGS_DIR = DEPLOY_DIR / "configs"
PROGRESS_DIR = DEPLOY_DIR / "progress"
MANUALS_DIR = DEPLOY_DIR / "manuals"

# 远程主机配置
REMOTE_WORK_DIR = "/vol1/docker/mycontainers/lanLens"
REMOTE_IMAGE_DIR = "/vol1/docker/mycontainers/from_buildx"

class RK3566Deployer:
    def __init__(self):
        self.ssh_client = None
        self.scp_client = None
        self.credentials = self.load_credentials()
        self.progress_log = []
        
    def load_credentials(self):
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
            
    def connect_ssh(self):
        """建立SSH连接"""
        try:
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self.ssh_client.connect(
                hostname=self.credentials['ip'],
                port=self.credentials['port'],
                username=self.credentials['username'],
                password=self.credentials['password']
            )
            self.scp_client = scp.SCPClient(self.ssh_client.get_transport())
            print("SSH连接成功")
            return True
        except Exception as e:
            print(f"SSH连接失败: {e}")
            return False
            
    def disconnect(self):
        """断开SSH连接"""
        if self.scp_client:
            self.scp_client.close()
        if self.ssh_client:
            self.ssh_client.close()
        print("已断开SSH连接")
        
    def run_local_command(self, command, cwd=None):
        """在本地执行命令"""
        print(f"执行本地命令: {command}")
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd,
                capture_output=True,
                text=True,
                check=True,
                encoding='utf-8',
                errors='replace'
            )
            print(f"命令输出: {result.stdout}")
            return True, result.stdout
        except subprocess.CalledProcessError as e:
            print(f"命令执行失败: {e}")
            print(f"错误输出: {e.stderr}")
            return False, e.stderr
            
    def run_remote_command(self, command):
        """在远程主机执行命令"""
        print(f"执行远程命令: {command}")
        try:
            stdin, stdout, stderr = self.ssh_client.exec_command(command)
            exit_status = stdout.channel.recv_exit_status()
            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            
            if exit_status != 0:
                print(f"远程命令执行失败: {error}")
                return False, error
            else:
                print(f"远程命令输出: {output}")
                return True, output
        except Exception as e:
            print(f"远程命令执行异常: {e}")
            return False, str(e)
    
    def execute_remote_command_with_credentials(self, command):
        """使用凭据执行远程命令（无人值守）"""
        print(f"使用凭据执行远程命令: {command}")
        try:
            # 使用paramiko直接执行命令，已建立SSH连接
            stdin, stdout, stderr = self.ssh_client.exec_command(command)
            exit_status = stdout.channel.recv_exit_status()
            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            
            if exit_status != 0:
                print(f"远程命令执行失败: {error}")
                return False, error
            else:
                print(f"远程命令输出: {output}")
                return True, output
        except Exception as e:
            print(f"远程命令执行异常: {e}")
            return False, str(e)
    
    def check_container_logs(self):
        """检查容器日志以诊断问题"""
        print("检查容器日志...")
        success, output = self.run_remote_command(
            f"cd {REMOTE_WORK_DIR} && docker compose logs --tail=100"
        )
        if success:
            print("容器日志:")
            print(output)
            return True, output
        else:
            print("无法获取容器日志")
            return False, None
    
    def view_remote_logs(self):
        """查看远程容器日志（无人值守）"""
        print("查看远程容器日志...")
        # 使用已建立的SSH连接执行命令
        success, output = self.run_remote_command(
            f"cd {REMOTE_WORK_DIR} && docker compose logs --tail=50"
        )
        if success:
            print("远程容器日志:")
            print(output)
            return True, output
        else:
            print("无法获取远程容器日志")
            return False, None
    
    def check_service_accessibility(self):
        """检查远程服务可访问性（无人值守）"""
        print("检查远程服务可访问性...")
        # 使用已建立的SSH连接执行命令
        success, output = self.run_remote_command(
            f"cd {REMOTE_WORK_DIR} && docker compose ps"
        )
        if success:
            print("容器状态:")
            print(output)
            # 检查容器是否正在运行
            if "Up" in output:
                print("服务正在运行")
                return True
            else:
                print("服务未运行")
                return False
        else:
            print("无法检查服务状态")
            return False
            
    def build_image(self):
        """本地构建Docker镜像"""
        print("开始构建Docker镜像...")
        
        # 修复shell脚本的换行符问题（Windows CRLF -> Linux LF）
        entrypoint_path = LOCAL_PROJECT_ROOT / "scripts" / "entrypoint.sh"
        if entrypoint_path.exists():
            print("修复entrypoint.sh换行符...")
            try:
                with open(entrypoint_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                # 将CRLF转换为LF
                content = content.replace('\r\n', '\n')
                with open(entrypoint_path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(content)
                print("换行符修复完成")
            except Exception as e:
                print(f"修复换行符失败: {e}")
        
        # 设置代理环境变量以解决网络问题
        env = os.environ.copy()
        env['HTTP_PROXY'] = 'http://127.0.0.1:7890'
        env['HTTPS_PROXY'] = 'http://127.0.0.1:7890'
        env['http_proxy'] = 'http://127.0.0.1:7890'
        env['https_proxy'] = 'http://127.0.0.1:7890'
        
        # 如果第一个代理不可用，尝试第二个代理
        alternate_env = os.environ.copy()
        alternate_env['HTTP_PROXY'] = 'http://192.168.123.51:7892'
        alternate_env['HTTPS_PROXY'] = 'http://192.168.123.51:7892'
        alternate_env['http_proxy'] = 'http://192.168.123.51:7892'
        alternate_env['https_proxy'] = 'http://192.168.123.51:7892'
        
        # 使用docker buildx构建多架构镜像
        build_cmd = [
            "docker", "buildx", "build",
            "--platform", "linux/arm64",
            "-t", "lanlens:rK3566",
            "--load",
            str(LOCAL_PROJECT_ROOT)
        ]
        
        try:
            print("尝试使用默认代理构建镜像...")
            result = subprocess.run(
                build_cmd,
                capture_output=True,
                text=True,
                check=True,
                cwd=LOCAL_PROJECT_ROOT,
                encoding='utf-8',
                errors='replace',
                env=env
            )
            print("镜像构建成功")
            return True
        except subprocess.CalledProcessError as e:
            print(f"使用默认代理构建失败: {e}")
            print(f"错误输出: {e.stderr}")
            print("尝试使用备用代理构建镜像...")
            try:
                result = subprocess.run(
                    build_cmd,
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=LOCAL_PROJECT_ROOT,
                    encoding='utf-8',
                    errors='replace',
                    env=alternate_env
                )
                print("镜像构建成功 (使用备用代理)")
                return True
            except subprocess.CalledProcessError as e2:
                print(f"使用备用代理构建也失败: {e2}")
                print(f"错误输出: {e2.stderr}")
                return False
            
    def save_image(self):
        """保存Docker镜像为tar文件"""
        print("保存Docker镜像...")
        image_tar = DEPLOY_DIR / "lanlens_rk3566-sqlite.tar"
        
        try:
            result = subprocess.run(
                ["docker", "save", "-o", str(image_tar), "lanlens:rK3566"],
                capture_output=True,
                text=True,
                check=True,
                encoding='utf-8',
                errors='replace'
            )
            print(f"镜像已保存到: {image_tar}")
            return True, str(image_tar)
        except subprocess.CalledProcessError as e:
            print(f"保存镜像失败: {e}")
            return False, None
            
    def upload_image(self, image_path):
        """上传镜像到远程主机"""
        print(f"上传镜像到远程主机: {image_path}")
        
        # 创建远程目录
        self.run_remote_command(f"mkdir -p {REMOTE_IMAGE_DIR}")
        
        # 上传文件
        try:
            self.scp_client.put(image_path, REMOTE_IMAGE_DIR)
            print("镜像上传成功")
            return True
        except Exception as e:
            print(f"镜像上传失败: {e}")
            return False
            
    def load_remote_image(self):
        """在远程主机加载镜像"""
        print("在远程主机加载镜像...")
        
        image_filename = "lanlens_rk3566-sqlite.tar"
        remote_image_path = f"{REMOTE_IMAGE_DIR}/{image_filename}"
        
        success, output = self.run_remote_command(f"docker load -i {remote_image_path}")
        if success:
            print("远程镜像加载成功")
            return True
        else:
            print("远程镜像加载失败")
            return False
            
    def deploy_containers(self):
        """部署容器"""
        print("部署容器...")
        
        # 创建远程工作目录
        self.run_remote_command(f"mkdir -p {REMOTE_WORK_DIR}")
        
        # 上传docker-compose.yml
        compose_file = CONFIGS_DIR / "docker-compose.yml"
        if compose_file.exists():
            self.scp_client.put(str(compose_file), f"{REMOTE_WORK_DIR}/docker-compose.yml")
            print("docker-compose.yml上传成功")
            
            # 在远程目录启动容器
            success, output = self.run_remote_command(
                f"cd {REMOTE_WORK_DIR} && docker compose up -d"
            )
            if success:
                print("容器部署成功")
                return True
            else:
                print("容器部署失败")
                return False
        else:
            print(f"找不到docker-compose.yml文件: {compose_file}")
            return False
            
    def verify_deployment(self):
        """验证部署是否成功"""
        print("验证部署...")
        
        # 检查容器是否运行
        success, output = self.run_remote_command(
            f"cd {REMOTE_WORK_DIR} && docker compose ps"
        )
        
        if success and "Up" in output:
            print("部署验证成功，容器正在运行")
            return True
        else:
            print("部署验证失败，容器未正常运行")
            return False
            
    def update_progress(self, step, status, details=""):
        """更新进度记录"""
        timestamp = datetime.now().isoformat()
        progress_entry = {
            "timestamp": timestamp,
            "step": step,
            "status": status,
            "details": details
        }
        self.progress_log.append(progress_entry)
        
        # 保存到文件
        progress_file = PROGRESS_DIR / f"deploy_progress_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(progress_file, 'w', encoding='utf-8') as f:
            json.dump(self.progress_log, f, ensure_ascii=False, indent=2)
            
    def full_deploy(self):
        """执行完整部署流程"""
        print("开始完整部署流程...")
        
        # 记录进度
        self.update_progress("部署开始", "INFO", "开始RK3566部署流程")
        
        # 连接SSH
        if not self.connect_ssh():
            self.update_progress("SSH连接", "ERROR", "无法连接到远程主机")
            return False
            
        try:
            # 构建镜像
            self.update_progress("构建镜像", "INFO", "开始构建Docker镜像")
            if not self.build_image():
                self.update_progress("构建镜像", "ERROR", "Docker镜像构建失败")
                return False
            self.update_progress("构建镜像", "SUCCESS", "Docker镜像构建成功")
            
            # 保存镜像
            self.update_progress("保存镜像", "INFO", "开始保存Docker镜像")
            success, image_path = self.save_image()
            if not success:
                self.update_progress("保存镜像", "ERROR", "Docker镜像保存失败")
                return False
            self.update_progress("保存镜像", "SUCCESS", "Docker镜像保存成功")
            
            # 上传镜像
            self.update_progress("上传镜像", "INFO", "开始上传镜像到远程主机")
            if not self.upload_image(image_path):
                self.update_progress("上传镜像", "ERROR", "镜像上传失败")
                return False
            self.update_progress("上传镜像", "SUCCESS", "镜像上传成功")
            
            # 加载远程镜像
            self.update_progress("加载远程镜像", "INFO", "开始在远程主机加载镜像")
            if not self.load_remote_image():
                self.update_progress("加载远程镜像", "ERROR", "远程镜像加载失败")
                return False
            self.update_progress("加载远程镜像", "SUCCESS", "远程镜像加载成功")
            
            # 部署容器
            self.update_progress("部署容器", "INFO", "开始部署容器")
            if not self.deploy_containers():
                self.update_progress("部署容器", "ERROR", "容器部署失败")
                return False
            self.update_progress("部署容器", "SUCCESS", "容器部署成功")
            
            # 验证部署
            self.update_progress("验证部署", "INFO", "开始验证部署")
            if not self.verify_deployment():
                self.update_progress("验证部署", "ERROR", "部署验证失败")
                # 检查容器日志以诊断问题
                self.check_container_logs()
                return False
            self.update_progress("验证部署", "SUCCESS", "部署验证成功")
            
            # 部署成功后查看日志确认状态
            print("部署成功，查看容器日志确认状态...")
            self.view_remote_logs()
            
            # 检查服务可访问性
            print("检查服务可访问性...")
            if self.check_service_accessibility():
                print("服务可正常访问")
            else:
                print("服务可能无法正常访问")
            
            self.update_progress("部署完成", "SUCCESS", "RK3566部署流程完成")
            print("部署流程全部完成!")
            return True
            
        except Exception as e:
            self.update_progress("部署异常", "ERROR", str(e))
            print(f"部署过程中发生异常: {e}")
            return False
        finally:
            self.disconnect()

if __name__ == "__main__":
    deployer = RK3566Deployer()
    deployer.full_deploy()