# 短链接平台

> 自己用的短链接服务，支持生成短链、自定义后缀、点击统计、链接管理。

## ✨ 功能
- 邮箱验证码注册 / 登录
- 创建短链接（自动生成或自定义后缀）
- 点击统计面板：日趋势、来源、设备、浏览器分布（Chart.js 图表）
- 链接管理：暂停 / 启用、删除（软删除）
- 缓存优化：Redis 缓存短码映射，跳转零数据库查询
- 异步任务：Celery 记录点击日志

## 🛠 技术栈
- **后端**：Python + Django 
- **数据库**：MySQL + Redis
- **异步**：Celery + Redis
- **前端**：原生 JS + Chart.js


## 📦 快速开始

### 1. 克隆仓库
git clone https://github.com/wangyuyue-gif/short-link.git
cd short-link

### 2. 创建虚拟环境 & 安装依赖
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

### 3. 配置环境变量
在项目根目录创建 `.env` 文件，内容参考 `.env.example`（提供一份示例文件）。

### 4. 初始化数据库
python manage.py migrate

### 5. 启动服务
python manage.py runserver

访问 http://127.0.0.1:8000


## 📁 项目结构
- `link/` 短链接核心逻辑
- `users/` 用户模块
- `templates/` 前端模板
- `static/` 静态文件

