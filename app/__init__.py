# Flask应用初始化文件

from flask import Flask
from config import env_config
import redis
import os

# 创建Redis连接池
redis_conn = None


def create_app(config_name='default'):
    """创建Flask应用实例"""
    app = Flask(__name__)
    
    # 加载配置
    app.config.from_object(env_config[config_name])
    
    # 初始化Redis连接
    global redis_conn
    redis_conn = redis.Redis(
        host=app.config['REDIS_HOST'],
        port=app.config['REDIS_PORT'],
        password=app.config['REDIS_PASSWORD'],
        decode_responses=True
    )
    
    # 注册蓝图
    from .routes import main_bp
    app.register_blueprint(main_bp)
    
    return app


# 创建默认应用实例
app = create_app()

# 导入路由和模型
from . import routes, models
