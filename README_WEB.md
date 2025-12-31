# 任务提交和结果收集系统

## 系统概述
这是一个基于网页的任务提交和结果收集系统，用于管理和监控 `.fil` 文件的处理任务。

## 系统功能

### 1. 任务状态显示
- **灰色**: 任务已提交，但尚未被客户端接收
- **黄色**: 任务正在处理中
- **绿色**: 任务处理完成，无错误
- **红色**: 任务处理失败，日志中包含错误信息

### 2. 文件提交
- 支持批量从本地硬盘提交 `.fil` 文件
- 支持单个文件提交

### 3. 任务管理
- 支持多选任务
- 自动选择所有失败任务
- 支持重新提交选中任务

### 4. 结果收集
- 实时收集任务执行日志
- 自动分析日志中的错误信息
- 更新任务状态

## 技术栈

### 后端
- **Python**: 主要开发语言
- **Flask**: Web框架
- **Redis**: 任务队列和状态存储
- **RQ**: Redis队列管理

### 前端
- **HTML/CSS/JavaScript**: 基础技术
- **Bootstrap**: UI框架
- **jQuery**: JavaScript库

### 客户端
- **Python**: 任务执行客户端
- **Bash**: 任务处理脚本 (`process.sh`)

## 系统架构

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   网页界面       │     │   后端API        │     │   Redis队列     │
│   (前端)         │────▶│   (Flask)        │────▶│                 │
└─────────────────┘     └─────────────────┘     └──────────┬────────┘
                                                           │
┌─────────────────┐     ┌─────────────────┐     ┌──────────▼────────┐
│   结果显示       │     │   状态管理       │     │   任务客户端     │
│   (前端)         │◀────│   (Redis)        │◀────│   (Python)       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## 目录结构

```
redis-tasks/
├── app/                    # 主应用目录
│   ├── __init__.py         # Flask应用初始化
│   ├── routes.py           # API路由
│   ├── models.py           # 数据模型
│   ├── static/             # 静态资源
│   │   ├── css/           # CSS文件
│   │   ├── js/            # JavaScript文件
│   │   └── images/        # 图片资源
│   └── templates/          # HTML模板
│       └── index.html     # 主页面模板
├── tasks/                  # 任务相关代码
│   ├── __init__.py
│   ├── tasks.py           # 任务定义
│   └── process.sh         # 任务处理脚本
├── config.py              # 配置文件
├── run.py                 # 应用启动脚本
└── requirements.txt       # 依赖列表
```

## 安装和运行

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 启动Redis服务器
```bash
redis-server
```

### 3. 启动RQ Worker
```bash
python -m rq worker default
```

### 4. 启动Web应用
```bash
python run.py
```

### 5. 访问网页
在浏览器中访问 `http://localhost:5000`

## API接口

### 1. 获取任务列表
- **URL**: `/api/tasks`
- **Method**: `GET`
- **Response**: JSON格式的任务列表

### 2. 提交任务
- **URL**: `/api/tasks/submit`
- **Method**: `POST`
- **Request Body**: 包含文件路径的JSON数据
- **Response**: 提交成功的任务信息

### 3. 重新提交任务
- **URL**: `/api/tasks/resubmit`
- **Method**: `POST`
- **Request Body**: 包含任务ID列表的JSON数据
- **Response**: 重新提交成功的任务信息

### 4. 获取任务状态
- **URL**: `/api/tasks/<task_id>`
- **Method**: `GET`
- **Response**: 单个任务的详细信息

### 5. 获取任务日志
- **URL**: `/api/tasks/<task_id>/log`
- **Method**: `GET`
- **Response**: 任务执行日志

## 任务处理流程

1. **任务提交**: 用户通过网页提交 `.fil` 文件
2. **任务入队**: 后端将任务信息存入Redis队列
3. **任务执行**: 客户端从队列中获取任务，执行 `process.sh` 脚本
4. **状态更新**: 客户端通过Redis回调更新任务状态
5. **结果收集**: 后端从Redis获取任务结果和日志
6. **日志分析**: 分析日志中的错误信息，更新任务状态
7. **结果显示**: 前端更新任务状态显示

## 配置说明

### Redis配置
在 `config.py` 中配置Redis连接信息：

```python
REDIS_HOST = 'localhost'
REDIS_PORT = 6379
REDIS_PASSWORD = ''
REDIS_DB = 0
```

### 任务配置
在 `tasks/tasks.py` 中配置任务执行相关参数：

```python
TASK_TIMEOUT = 3600  # 任务超时时间（秒）
PROCESS_SCRIPT = 'process.sh'  # 任务处理脚本
```

## 客户端部署

将客户端代码部署到多个服务器上，每个服务器启动一个RQ Worker进程：

```bash
python -m rq worker default
```

## 监控和维护

### 查看任务状态
通过Redis命令行工具查看任务队列状态：

```bash
redis-cli rq info
```

### 查看日志
查看Web应用日志：

```bash
tail -f app.log
```

## 扩展建议

1. **添加用户认证**: 支持多用户访问和权限控制
2. **添加任务优先级**: 支持设置任务执行优先级
3. **添加任务依赖**: 支持设置任务间的依赖关系
4. **添加统计功能**: 提供任务执行统计和报告
5. **添加邮件通知**: 任务完成或失败时发送邮件通知
6. **支持更多任务类型**: 支持除 `.fil` 文件外的其他任务类型

## 故障排除

### 任务一直显示为灰色
- 检查Redis服务器是否正常运行
- 检查RQ Worker是否正常启动
- 检查网络连接是否正常

### 任务显示为红色
- 查看任务日志，分析错误原因
- 检查 `process.sh` 脚本是否正确执行
- 检查 `.fil` 文件是否损坏

### 网页无法访问
- 检查Flask应用是否正常运行
- 检查端口是否被占用
- 检查防火墙设置

## 开发说明

### 前端开发
- 主页面模板：`app/templates/index.html`
- 样式文件：`app/static/css/style.css`
- JavaScript文件：`app/static/js/app.js`

### 后端开发
- API路由：`app/routes.py`
- 数据模型：`app/models.py`
- 任务处理：`tasks/tasks.py`

### 测试
- 单元测试：`tests/` 目录下
- 运行测试：`python -m pytest`

## 许可证

本项目采用MIT许可证，详见 `LICENSE` 文件。