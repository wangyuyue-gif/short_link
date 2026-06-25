# 短链接平台

> 一个功能完整的短链接服务平台，支持短链生成、点击统计、链接管理，并内置 AI 智能助手，可通过自然语言对话管理短链接。

## ✨ 功能

### 用户系统
- 邮箱验证码注册 / 登录，无需设置密码
- 登录后可管理个人的所有短链接

### 短链接管理
- 创建短链接：自动生成 6 位短码，也支持自定义后缀
- 链接列表：按创建时间倒序查看所有短链接
- 链接详情：查看原始网址、状态、点击量、创建时间
- 状态控制：启用 / 暂停
- 删除链接：软删除，不可恢复

### 点击统计
- 可视化统计面板，基于 Chart.js
- 每日点击趋势、访问来源、设备类型、浏览器分布


### AI 智能助手
- 基于 LangChain + 通义千问 (DashScope)
- 自然语言操作：创建、查询、启停、删除短链接
- 网站 FAQ 问答
- 会话历史自动保存
- 完整的请求追踪日志和回调监控

## 🛠 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Python + Django 6.0 |
| 数据库 | MySQL |
| 缓存 | Redis |
| 异步任务 | Celery + Redis |
| AI 框架 | LangChain + LangChain Community |
| 大模型 | 通义千问 (DashScope) |
| 前端 | 原生 JavaScript + Chart.js |

## 📦 快速开始

### 1. 克隆仓库
```bash
git clone https://github.com/wangyuyue-gif/short-link.git
cd short-link
```

### 2. 安装依赖
```bash
python -m venv venv
venv\Scripts\activate    # Windows
pip install -r requirements.txt
```

### 3. 配置环境变量
在项目根目录创建 `.env` 文件，参考 `.env.example`：

```ini
SECRET_KEY=your-secret-key
DEBUG=True
DB_NAME=short_link
DB_USER=root
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=3306
EMAIL_HOST_USER=your-email@qq.com
EMAIL_HOST_PASSWORD=your-auth-code
DASHSCOPE_API_KEY=your-dashscope-key
```

### 4. 初始化数据库
```bash
python manage.py migrate
```

### 5. 启动 Redis
确保 Redis 运行在 `127.0.0.1:6379`。

### 6. 启动 Celery（可选）
```bash
celery -A short_link worker -l info -P solo
```

### 7. 启动服务
```bash
python manage.py runserver
```
访问 http://127.0.0.1:8000

## 📁 项目结构
```
short_link/
├── link/              # 短链接核心（模型、跳转、视图）
├── users/             # 用户模块（注册、登录）
├── stats/             # 统计模块
├── agent/             # AI 助手接口
├── agent_tools/       # 工具函数、提示词、回调
│   ├── tools.py       # 5 个 LangChain 工具
│   ├── callbacks.py   # 执行流程回调监控
│   └── system_prompt.py  # 系统提示词
├── templates/         # 前端模板
├── short_link/        # Django 配置
├── logs/              # 日志文件（已 gitignore）
├── .env.example
└── requirements.txt
```

## 🤖 AI 助手

登录后在首页对话窗口与 AI 交互，支持：

| 意图 | 示例 |
|------|------|
| 创建短链接 | "帮我创建短链接 https://example.com" |
| 自定义后缀 | "创建短链接 https://example.com 后缀用 mylink" |
| 查看列表 | "列出我的短链接" |
| 查看详情 | "查看 abc123 的详情" |
| 启用链接 | "启用 abc123" |
| 暂停链接 | "暂停 abc123" |
| 删除链接 | "删除 abc123" |
| 网站 FAQ | "这个网站是做什么的？" |

### 架构
```
用户消息 → AgentChatView
              ├── trace_id 请求追踪
              ├── Redis 会话历史
              ├── agent.invoke()
              │     ├── LLM 推理 (通义千问)
              │     └── 工具调用 → tools.py
              ├── 提取回复
              └── 保存历史 → Redis
```

日志输出到 `logs/agent.log`，包含 trace_id、工具调用、异常堆栈。