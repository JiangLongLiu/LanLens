# RK3566-OECT-4-fnOS LanLens 部署项目

## 项目概述

本项目实现了将LanLens应用从本地构建并部署到RK3566-OECT-4-fnOS远程主机的自动化流程。整个过程包括镜像构建、打包、上传、部署和验证，全部通过Python脚本实现无人值守操作。

## 目录结构

```
docs/rk3566-oect-4-fnOS-deploy/
├── password.csv              # 远程主机登录凭据
├── README.md                 # 本文件
├── PROJECT_SUMMARY.md        # 项目总结文档
├── scripts/                  # 自动化脚本目录
│   ├── deploy.py            # 主部署脚本
│   ├── ssh_command.py       # SSH命令执行工具（无人值守）
│   └── requirements.txt     # Python依赖
├── plans/                    # 计划文档目录
│   └── DEPLOYMENT_PLAN.md   # 部署计划文档
├── progress/                 # 进度记录目录
│   └── DEPLOYMENT_PROGRESS.md # 进度跟踪文档
├── configs/                  # 配置文件目录
│   └── docker-compose.yml   # Docker Compose配置
└── manuals/                  # 用户手册目录
    └── USER_MANUAL.md       # 用户操作手册
```

## 部署流程

1. **本地构建镜像** - 使用Docker Buildx构建适用于ARM64架构的镜像
2. **保存镜像** - 将构建的镜像保存为tar文件
3. **上传镜像** - 使用SCP将镜像上传到远程主机
4. **加载镜像** - 在远程主机上加载Docker镜像
5. **部署容器** - 使用Docker Compose启动容器
6. **验证部署** - 检查容器运行状态

## 常用工具和命令

### 部署工具
- **主部署脚本**: `scripts/deploy.py` - 完整的自动化部署流程
- **SSH命令工具**: `scripts/ssh_command.py` - 执行远程命令（无人值守）

### 常用命令示例
```bash
# 执行完整部署
python scripts/deploy.py

# 执行远程命令（如查看容器状态）
python scripts/ssh_command.py "docker compose -f /vol1/docker/mycontainers/lanLens/docker-compose.yml ps"

# 查看容器日志
python scripts/ssh_command.py "docker compose -f /vol1/docker/mycontainers/lanLens/docker-compose.yml logs --tail=50"
```

## 快速开始

### 前置条件

- Python 3.7+
- Docker Desktop (支持多架构构建)
- 网络连接可达RK3566-OECT-4-fnOS主机

### 安装依赖

```bash
cd docs/rk3566-oect-4-fnOS-deploy/scripts
pip install -r requirements.txt
```

### 执行部署

```bash
python deploy.py
```

## 配置文件说明

### password.csv

包含远程主机的登录凭据，格式如下：
```
IP地址,用户名,密码,SSH端口,备注
192.168.123.54,root,1234567890,22,RK3566-OECT-4-fnOS主机
```

### docker-compose.yml

定义了LanLens容器的运行配置，包括端口映射、卷挂载、环境变量等。

#### 数据库配置

本项目使用 **PostgreSQL 17** 作为数据库后端，针对 RK3566 4GB 内存进行了优化：

- **PostgreSQL 服务**: 使用 `postgres:17-alpine` 镜像
- **内存优化**: 
  - shared_buffers: 256MB
  - effective_cache_size: 1GB
  - work_mem: 16MB
  - max_connections: 50
- **容器资源限制**:
  - PostgreSQL 容器: 最大 512MB，预留 256MB
  - LanLens 容器: 最大 768MB，预留 384MB

#### 数据库连接参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| POSTGRES_HOST | postgres | PostgreSQL 主机名 |
| POSTGRES_PORT | 5432 | PostgreSQL 端口 |
| POSTGRES_USER | lanlens | 数据库用户名 |
| POSTGRES_PASSWORD | lanlens_secure_password | 数据库密码 |
| POSTGRES_DB | lanlens | 数据库名称 |

> ⚠️ **安全提示**: 生产环境请务必修改默认密码！

## 数据迁移

### 从 SQLite 迁移到 PostgreSQL

如果之前使用 SQLite，需要迁移数据：

1. 备份现有数据：
```bash
python scripts/ssh_command.py "cp -r /vol1/docker/mycontainers/lanLens/data /vol1/docker/mycontainers/lanLens/data_backup"
```

2. 部署新版本后，数据会自动初始化到 PostgreSQL

3. 如需导入旧数据，请使用数据库迁移工具

## 安全注意事项

- 请妥善保管password.csv文件，不要提交到版本控制系统
- 建议在生产环境中使用SSH密钥认证代替密码认证
- 定期更换远程主机密码

## 故障排除

如果部署过程中遇到问题，请检查：
1. SSH连接是否正常
2. Docker服务是否在远程主机上运行
3. 端口是否被防火墙阻止
4. 查看progress目录下的进度日志文件

## 相关文档

- [部署计划文档](plans/DEPLOYMENT_PLAN.md) - 详细的部署计划和架构设计
- [进度记录](progress/DEPLOYMENT_PROGRESS.md) - 部署进度跟踪
- [用户操作手册](manuals/USER_MANUAL.md) - 最终用户操作指南
- [项目总结文档](PROJECT_SUMMARY.md) - 项目完成总结

## 服务访问信息

- **Web界面**: http://192.168.123.54:26565
- **API文档**: http://192.168.123.54:26565/api/docs
- **默认凭据**: admin / admin (首次登录需更改密码)

## 维护提示

- 定期备份数据目录: `/vol1/docker/mycontainers/lanLens/data`
- 监控容器状态: 使用SSH命令工具查看容器运行状态
- 更新应用: 修改代码后重新运行部署脚本即可