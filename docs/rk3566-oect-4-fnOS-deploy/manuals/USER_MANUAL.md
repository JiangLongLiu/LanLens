# LanLens RK3566 部署用户操作手册

## 简介

本手册指导您如何使用自动化工具将LanLens应用部署到RK3566-OECT-4-fnOS远程主机。整个过程完全自动化，无需手动干预。

## 系统要求

### 本地环境
- 操作系统: Windows 10/11, macOS 或 Linux
- Python 3.7 或更高版本
- Docker Desktop 已安装并运行
- 网络连接正常

### 远程环境
- RK3566-OECT-4-fnOS 主机
- SSH 服务已启用
- Docker 和 Docker Compose 已安装
- 足够的存储空间用于镜像和容器

## 准备工作

### 1. 获取部署文件

确保您拥有以下文件结构：
```
docs/rk3566-oect-4-fnOS-deploy/
├── password.csv              # 远程主机登录凭据
├── README.md                 # 项目说明
├── scripts/                  # 自动化脚本目录
│   ├── deploy.py            # 主部署脚本
│   └── requirements.txt     # Python依赖
├── configs/                  # 配置文件目录
│   └── docker-compose.yml   # Docker Compose配置
└── manuals/                  # 用户手册目录
    └── USER_MANUAL.md       # 本手册
```

### 2. 配置远程主机凭据

编辑 `password.csv` 文件，填入您的远程主机信息：
```
IP地址,用户名,密码,SSH端口,备注
192.168.123.54,root,1234567890,22,RK3566-OECT-4-fnOS主机
```

**注意**: 请妥善保管此文件，不要将其提交到公共代码仓库。

### 3. 安装Python依赖

打开终端，导航到scripts目录并安装依赖：
```bash
cd docs/rk3566-oect-4-fnOS-deploy/scripts
pip install -r requirements.txt
```

## 部署步骤

### 1. 执行部署

在终端中运行部署脚本：
```bash
python deploy.py
```

### 2. 监控部署过程

部署脚本会自动执行以下步骤：
1. 连接到远程SSH主机
2. 构建适用于ARM64架构的Docker镜像
3. 将镜像保存为tar文件
4. 使用SCP上传镜像到远程主机
5. 在远程主机加载镜像
6. 使用Docker Compose部署容器
7. 验证部署是否成功

### 3. 查看部署日志

部署过程中会产生日志文件，保存在 `progress/` 目录下，文件名格式为 `deploy_progress_YYYYMMDD_HHMMSS.json`。

## 故障排除

### 常见问题

#### 1. SSH连接失败
- 检查远程主机IP地址和端口是否正确
- 确认网络连接正常
- 验证用户名和密码是否正确

#### 2. Docker构建失败
- 确保Docker Desktop正在运行
- 检查Dockerfile是否存在且正确
- 确认有足够的磁盘空间

#### 3. 镜像上传失败
- 检查网络连接稳定性
- 确认远程主机有足够存储空间
- 验证SCP权限

#### 4. 容器启动失败
- 检查端口是否被占用
- 验证docker-compose.yml配置是否正确
- 查看远程主机Docker服务状态

### 日志查看

查看远程主机上的容器日志：
```bash
ssh root@192.168.123.54
cd /vol1/docker/mycontainers/lanLens
docker-compose logs
```

## 维护操作

### 更新应用

要更新LanLens应用到新版本：
1. 修改本地代码
2. 重新运行部署脚本: `python deploy.py`
3. 脚本会自动构建新镜像并部署

### 备份数据

容器数据卷位于远程主机的 `/vol1/docker/mycontainers/lanLens/data` 目录，定期备份此目录以防数据丢失。

### 停止服务

停止远程主机上的LanLens容器：
```bash
ssh root@192.168.123.54
cd /vol1/docker/mycontainers/lanLens
docker-compose down
```

### 启动服务

启动远程主机上的LanLens容器：
```bash
ssh root@192.168.123.54
cd /vol1/docker/mycontainers/lanLens
docker-compose up -d
```

## 安全建议

1. **更改默认密码**: 部署后立即更改所有默认密码
2. **使用SSH密钥**: 推荐使用SSH密钥认证代替密码认证
3. **限制访问**: 配置防火墙规则，仅允许必要的IP访问
4. **定期更新**: 保持系统和软件包更新
5. **监控日志**: 定期检查系统和安全日志

## 技术支持

如遇到无法解决的问题，请收集以下信息并寻求技术支持：
- 部署日志文件
- 错误消息截图
- 系统环境信息
- 网络配置信息