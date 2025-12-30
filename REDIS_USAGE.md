# Redis服务器启动程序使用说明

## 概述

这个Redis启动程序按照settings.py的配置启动Redis服务器，并提供3个数据库用于分布式任务系统的不同用途：

- **DB1 (1)**: 从Server向Client传递任务
- **DB2 (2)**: 从Client向Server返回接收到信息
- **DB3 (3)**: 从Client向Server返回处理结果的log

## 文件说明

### 1. start_redis.py - 完整启动程序
功能最完整的Redis启动程序，包含：
- 自动检查Redis安装
- 创建配置文件
- 启动Redis服务器
- 连接测试
- 服务器监控

### 2. quick_start_redis.py - 快速检查程序
简单的连接检查程序，快速验证Redis是否运行。

### 3. settings.py - 更新后的配置
已更新配置，包含三数据库架构：
```python
REDIS_DB_TASK_QUEUE = 1    # 任务传递
REDIS_DB_ACK = 2           # 接收确认
REDIS_DB_LOG = 3           # 处理日志
```

## 使用方法

### 方式一：完整启动（推荐）
```bash
# 启动Redis服务器
python start_redis.py

# 或者启动并监控
python start_redis.py --monitor
```

### 方式二：快速检查
```bash
# 检查Redis是否运行
python quick_start_redis.py
```

## 程序功能详解

### start_redis.py 功能

1. **环境检查**
   - 检查Redis是否已安装
   - 检查端口是否被占用
   - 验证配置参数

2. **配置管理**
   - 自动生成Redis配置文件
   - 设置密码保护
   - 配置内存限制

3. **启动管理**
   - 启动Redis服务器
   - 监控进程状态
   - 处理优雅关闭

4. **监控功能**
   - 实时显示服务器状态
   - 内存使用情况
   - 连接数统计
   - 命令处理统计

### quick_start_redis.py 功能

1. **连接测试**
   - 测试Redis连接
   - 验证三个数据库可用性

2. **状态设置**
   - 设置就绪状态标志
   - 记录数据库配置信息

## 数据库用途

### DB1 - 任务队列 (REDIS_DB_TASK_QUEUE = 1)
**用途**: Server向Client发送分布式任务
- 存储任务队列
- 任务状态跟踪
- 任务优先级管理

**使用示例**:
```python
import redis
from settings import *

r = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    password=REDIS_PASSWORD,
    db=REDIS_DB_TASK_QUEUE
)

# Server添加任务
r.lpush("task_queue", "process_file:/path/to/file")
```

### DB2 - 确认队列 (REDIS_DB_ACK = 2)
**用途**: Client向Server返回任务接收确认
- 任务接收状态
- 处理进度更新
- 异常通知

**使用示例**:
```python
import redis
from settings import *

r = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    password=REDIS_PASSWORD,
    db=REDIS_DB_ACK
)

# Client发送确认
r.set("task_ack:job_id_123", "received", ex=3600)
```

### DB3 - 日志队列 (REDIS_DB_LOG = 3)
**用途**: Client向Server返回处理结果和日志
- 执行结果存储
- 错误日志记录
- 性能统计信息

**使用示例**:
```python
import redis
from settings import *

r = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    password=REDIS_PASSWORD,
    db=REDIS_DB_LOG
)

# Client发送日志
r.lpush("execution_log", "job_id_123:SUCCESS:处理完成")
```

## 监控和故障排除

### 查看Redis状态
```bash
# 查看Redis进程
ps aux | grep redis

# 查看Redis日志
tail -f /var/log/redis/redis-server.log

# 连接Redis客户端
redis-cli -h 10.128.4.230 -p 6379 -a this_is_a_strong_password
```

### 常见问题

1. **Redis未安装**
   ```
   ❌ Redis未安装或不在PATH中
   ```
   解决：安装Redis或添加到PATH

2. **端口被占用**
   ```
   端口 6379 已被占用，可能Redis已在运行
   ```
   解决：停止现有Redis实例或使用其他端口

3. **密码错误**
   ```
   认证失败
   ```
   解决：检查settings.py中的密码配置

## 系统集成

这个三数据库架构支持以下工作流：

1. **任务分发**: Server → DB1 → Client
2. **确认返回**: Client → DB2 → Server  
3. **结果反馈**: Client → DB3 → Server

每个数据库专门处理特定类型的消息，提高系统可靠性和性能。