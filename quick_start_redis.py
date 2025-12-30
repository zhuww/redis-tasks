#!/usr/bin/env python3
"""
快速Redis启动脚本
按照settings.py的配置快速启动Redis并提供3个数据库
"""

import redis
import time
from settings import *

def check_and_start_redis():
    """检查并启动Redis服务"""
    print("🚀 Redis快速启动程序")
    print("=" * 40)
    
    try:
        # 尝试连接到Redis
        print("检查Redis连接...")
        r = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            password=REDIS_PASSWORD,
            db=1
        )
        
        # 测试连接
        r.ping()
        print("✅ Redis已运行")
        
        # 测试所有数据库
        for db in [1, 2, 3]:
            test_conn = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                password=REDIS_PASSWORD,
                db=db
            )
            test_conn.ping()
            print(f"✓ DB{db} 可用")
        
        # 设置数据库标识
        r.set("redis_ready", "true", ex=300)  # 5分钟过期
        r.set("db_config", "DB1:任务传递, DB2:接收确认, DB3:处理日志")
        
        print("\n📋 数据库配置:")
        print("  DB1: Server → Client 任务传递")
        print("  DB2: Client → Server 接收确认")
        print("  DB3: Client → Server 处理日志")
        print("\n✅ Redis服务器就绪!")
        
        return True
        
    except redis.ConnectionError:
        print("❌ Redis未运行")
        print("请启动Redis服务器:")
        print("  redis-server")
        print("或使用完整启动程序:")
        print("  python start_redis.py")
        return False
        
    except Exception as e:
        print(f"❌ 连接错误: {e}")
        return False

if __name__ == "__main__":
    check_and_start_redis()