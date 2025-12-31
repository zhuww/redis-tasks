# 应用配置文件

import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Config:
    """应用配置类"""
    
    # Flask配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    DEBUG = os.environ.get('DEBUG', 'True').lower() in ('true', '1', 'yes')
    
    # Redis配置
    REDIS_HOST = os.environ.get('REDIS_HOST') or 'localhost'
    REDIS_PORT = int(os.environ.get('REDIS_PORT') or 6379)
    REDIS_PASSWORD = os.environ.get('REDIS_PASSWORD') or ''
    
    # 数据库配置
    REDIS_DB_TASK_QUEUE = 0    # DB1: 任务队列
    REDIS_DB_TASK_STATUS = 1   # DB2: 任务状态
    REDIS_DB_LOG = 2           # DB3: 日志存储
    
    # 任务配置
    TASK_TIMEOUT = int(os.environ.get('TASK_TIMEOUT') or 3600)  # 任务超时时间（秒）
    PROCESS_SCRIPT = os.environ.get('PROCESS_SCRIPT') or 'process.sh'  # 任务处理脚本
    
    # RQ配置
    QUEUES = ['default']
    
    # 应用配置
    APP_NAME = '任务提交和结果收集系统'
    APP_VERSION = '1.0.0'
    
    # 日志配置
    LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'
    
    # 页面配置
    PER_PAGE = int(os.environ.get('PER_PAGE') or 20)  # 每页显示的任务数量


# 开发环境配置
class DevelopmentConfig(Config):
    DEBUG = True
    LOG_LEVEL = 'DEBUG'


# 测试环境配置
class TestingConfig(Config):
    TESTING = True
    REDIS_DB_TASK_QUEUE = 4
    REDIS_DB_TASK_STATUS = 5
    REDIS_DB_LOG = 6


# 生产环境配置
class ProductionConfig(Config):
    DEBUG = False
    LOG_LEVEL = 'WARNING'


# 配置映射
env_config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
