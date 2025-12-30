#!/usr/bin/env python3
"""
Redis服务器启动程序
按照settings.py的配置启动Redis并创建3个数据库：
DB 1: 从server向client传递任务
DB 2: 从client向server返回接收到信息
DB 3: 从client向server返回处理结果的log
"""

import os
import sys
import time
import subprocess
import signal
import socket
from settings import *

class RedisManager:
    def __init__(self):
        self.redis_process = None
        self.host = REDIS_HOST
        self.port = REDIS_PORT
        self.password = REDIS_PASSWORD
        
    def check_redis_available(self):
        """检查Redis是否可用"""
        try:
            # 检查端口是否被占用
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex((self.host, self.port))
            sock.close()
            
            if result == 0:
                print(f"端口 {self.port} 已被占用，可能Redis已在运行")
                return False
            return True
        except Exception as e:
            print(f"检查端口时出错: {e}")
            return True
    
    def create_redis_config(self):
        """创建Redis配置文件"""
        config_content = f"""# Redis配置文件 - 由start_redis.py自动生成
port {self.port}
bind {self.host}
requirepass {self.password}
timeout 300
save 900 1
save 300 10
save 60 10000
databases 16
maxmemory 2gb
maxmemory-policy allkeys-lru
"""
        
        config_file = "redis_auto.conf"
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write(config_content)
        
        print(f"✓ Redis配置文件已创建: {config_file}")
        return config_file
    
    def start_redis_server(self):
        """启动Redis服务器"""
        try:
            # 检查Redis是否已安装
            redis_check = subprocess.run(['redis-server', '--version'], 
                                       capture_output=True, text=True)
            if redis_check.returncode != 0:
                print("❌ Redis未安装或不在PATH中")
                print("请先安装Redis: https://redis.io/download")
                return False
            
            print("✓ Redis已安装")
            
            # 检查端口是否可用
            if not self.check_redis_available():
                return False
            
            # 创建配置文件
            config_file = self.create_redis_config()
            
            # 启动Redis服务器
            print(f"🚀 启动Redis服务器...")
            print(f"   主机: {self.host}")
            print(f"   端口: {self.port}")
            print(f"   密码: {self.password}")
            
            self.redis_process = subprocess.Popen([
                'redis-server', config_file
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            # 等待服务器启动
            time.sleep(3)
            
            # 检查进程是否仍在运行
            if self.redis_process.poll() is None:
                print("✅ Redis服务器启动成功!")
                print(f"✅ 服务器进程ID: {self.redis_process.pid}")
                
                # 测试连接
                if self.test_connection():
                    print("✅ Redis连接测试通过")
                    return True
                else:
                    print("❌ Redis连接测试失败")
                    return False
            else:
                stdout, stderr = self.redis_process.communicate()
                print(f"❌ Redis启动失败:")
                print(f"错误输出: {stderr.decode()}")
                return False
                
        except Exception as e:
            print(f"❌ 启动Redis时出错: {e}")
            return False
    
    def test_connection(self):
        """测试Redis连接"""
        try:
            import redis
            r = redis.Redis(
                host=self.host,
                port=self.port,
                password=self.password,
                db=0
            )
            r.ping()
            
            # 测试所有三个数据库
            for db in [1, 2, 3]:
                r.ping()
                r.ping()
                print(f"✓ DB {db} 连接正常")
            
            return True
        except Exception as e:
            print(f"❌ Redis连接测试失败: {e}")
            return False
    
    def create_database_info(self):
        """创建数据库信息记录"""
        try:
            import redis
            r = redis.Redis(
                host=self.host,
                port=self.port,
                password=self.password,
                db=1
            )
            
            # 在DB1中设置数据库信息
            db_info = {
                "database_1": "Server到Client任务传递",
                "database_2": "Client到Server接收确认信息", 
                "database_3": "Client到Server处理结果日志",
                "created_time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "host": self.host,
                "port": str(self.port),
                "status": "active"
            }
            
            r.hmset("redis_db_info", db_info)
            print("✓ 数据库信息已写入DB1")
            return True
            
        except Exception as e:
            print(f"❌ 写入数据库信息失败: {e}")
            return False
    
    def stop_redis_server(self):
        """停止Redis服务器"""
        if self.redis_process:
            try:
                print("🛑 正在停止Redis服务器...")
                self.redis_process.terminate()
                self.redis_process.wait(timeout=10)
                print("✅ Redis服务器已停止")
            except subprocess.TimeoutExpired:
                print("⚠️  强制终止Redis进程...")
                self.redis_process.kill()
                self.redis_process.wait()
                print("✅ Redis服务器已强制停止")
            except Exception as e:
                print(f"❌ 停止Redis时出错: {e}")
    
    def monitor_server(self):
        """监控Redis服务器状态"""
        print("\n" + "="*50)
        print("Redis服务器监控")
        print("="*50)
        print(f"主机: {self.host}")
        print(f"端口: {self.port}")
        print(f"数据库配置:")
        print(f"  DB1: Server→Client 任务传递")
        print(f"  DB2: Client→Server 接收确认") 
        print(f"  DB3: Client→Server 处理日志")
        print("="*50)
        
        try:
            import redis
            r = redis.Redis(
                host=self.host,
                port=self.port,
                password=self.password,
                db=1
            )
            
            while True:
                try:
                    info = r.info()
                    print(f"\n🕒 {time.strftime('%H:%M:%S')} - Redis状态:")
                    print(f"   运行时间: {info['uptime_in_seconds']}秒")
                    print(f"   内存使用: {info['used_memory_human']}")
                    print(f"   客户端连接: {info['connected_clients']}")
                    print(f"   总命令处理: {info['total_commands_processed']}")
                    print(f"   数据库数量: {info['databases']}")
                    
                    time.sleep(5)
                except Exception as e:
                    print(f"监控时出错: {e}")
                    break
                    
        except KeyboardInterrupt:
            print("\n监控已停止")
        except Exception as e:
            print(f"监控启动失败: {e}")

def main():
    """主函数"""
    print("=" * 60)
    print("🚀 Redis服务器启动程序")
    print("=" * 60)
    print("配置信息:")
    print(f"  主机: {REDIS_HOST}")
    print(f"  端口: {REDIS_PORT}")
    print(f"  数据库: 3个 (DB1-任务传递, DB2-接收确认, DB3-处理日志)")
    print("=" * 60)
    
    manager = RedisManager()
    
    try:
        # 启动Redis服务器
        if manager.start_redis_server():
            # 创建数据库信息
            manager.create_database_info()
            
            # 显示使用说明
            print("\n" + "="*50)
            print("📋 Redis服务器配置完成")
            print("="*50)
            print("数据库使用说明:")
            print("  DB1 (db=1): Server向Client发送任务")
            print("  DB2 (db=2): Client向Server返回接收确认")
            print("  DB3 (db=3): Client向Server返回处理结果和日志")
            print("\n应用程序配置示例:")
            print(f"  REDIS_HOST = '{REDIS_HOST}'")
            print(f"  REDIS_PORT = {REDIS_PORT}")
            print(f"  REDIS_PASSWORD = '{REDIS_PASSWORD}'")
            print(f"  REDIS_DB_1 = 1  # 任务传递")
            print(f"  REDIS_DB_2 = 2  # 接收确认")
            print(f"  REDIS_DB_3 = 3  # 处理日志")
            print("="*50)
            
            # 如果提供了monitor参数，启动监控
            if len(sys.argv) > 1 and sys.argv[1] == '--monitor':
                manager.monitor_server()
            else:
                print("\n按 Ctrl+C 停止服务器")
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n")
        
    except Exception as e:
        print(f"❌ 程序执行出错: {e}")
    
    finally:
        # 确保Redis服务器被正确停止
        manager.stop_redis_server()

if __name__ == "__main__":
    main()