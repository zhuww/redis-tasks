# REDIS_URL = 'redis://10.128.4.230'

# You can also specify the Redis DB to use
REDIS_HOST = '10.128.4.230'
# REDIS_HOST = '10.128.8.22'
REDIS_PORT = 6379
REDIS_PASSWORD = 'this_is_a_strong_password'

# 数据库配置 - 三数据库架构
REDIS_DB_TASK_QUEUE = 1    # DB1: Server向Client传递任务
REDIS_DB_ACK = 2           # DB2: Client向Server返回接收确认
REDIS_DB_LOG = 3           # DB3: Client向Server返回处理结果日志

# 兼容性 - 保留原有配置
REDIS_DB = REDIS_DB_TASK_QUEUE
REDIS_KEY = 'search'

# Queues to listen on
QUEUES = ['high', 'normal', 'low']

