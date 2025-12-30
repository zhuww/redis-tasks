#!/usr/bin/env python3
"""
Redis 回调功能验证测试
测试 runcommand 函数是否正确地通过 DB2 和 DB3 返回任务开始和任务结果
"""

import os
import sys
import time
import json
import redis
import subprocess
import threading
import signal

# 添加当前目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import settings
import tasks

def start_redis_server():
    """启动一个测试用的 Redis 服务器"""
    print("🚀 启动 Redis 服务器...")
    try:
        # 使用当前目录下的 redis-server 配置文件启动服务器
        cmd = ['redis-server', '--daemonize', 'yes', '--port', '6379']
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✓ Redis 服务器启动成功")
            return True
        else:
            print(f"❌ Redis 服务器启动失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 启动 Redis 服务器时出错: {e}")
        return False

def test_redis_connection():
    """测试 Redis 连接"""
    print("\n🔌 测试 Redis 连接...")
    try:
        # 测试 DB2 连接
        r_ack = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            db=settings.REDIS_DB_ACK
        )
        r_ack.ping()
        print("✓ DB2 连接成功")
        
        # 测试 DB3 连接
        r_log = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            db=settings.REDIS_DB_LOG
        )
        r_log.ping()
        print("✓ DB3 连接成功")
        
        return r_ack, r_log
    except Exception as e:
        print(f"❌ Redis 连接失败: {e}")
        return None, None

def test_runcommand_callbacks():
    """测试 runcommand 函数的回调功能"""
    print("\n⚡ 测试 runcommand 回调功能...")
    
    # 创建 Redis 连接
    r_ack, r_log = test_redis_connection()
    if not r_ack or not r_log:
        return False
    
    # 清空 Redis 列表
    try:
        r_ack.delete('task_start')
        r_log.delete('task_result')
        print("✓ 已清空 Redis 列表")
    except Exception as e:
        print(f"❌ 清空 Redis 列表失败: {e}")
        return False
    
    # 创建临时目录
    temp_dir = os.path.join(os.getcwd(), "test_callbacks")
    os.makedirs(temp_dir, exist_ok=True)
    
    try:
        # 创建测试文件
        test_file = os.path.join(temp_dir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("Hello, Redis Callbacks!")
        
        # 执行 runcommand
        commands = [
            "echo '开始测试回调功能'",
            f"echo '当前目录: {temp_dir}'",
            f"type \"{test_file}\"",
            "echo '回调功能测试完成'"
        ]
        
        print(f"📝 执行命令: {commands}")
        result = tasks.runcommand(temp_dir, commands)
        print(f"📤 命令执行结果:\n{result}")
        
        # 等待一小段时间确保 Redis 操作完成
        time.sleep(1)
        
        # 检查 DB2 中的任务开始通知
        try:
            start_notifications = r_ack.lrange('task_start', 0, -1)
            print(f"📥 DB2 任务开始通知数量: {len(start_notifications)}")
            
            if len(start_notifications) > 0:
                start_data = json.loads(start_notifications[0])
                print(f"📥 DB2 任务开始通知内容:")
                print(json.dumps(start_data, indent=2, ensure_ascii=False))
                
                # 验证关键字段
                required_fields = ['job_id', 'host', 'status', 'timestamp', 'command', 'working_dir']
                missing_fields = [field for field in required_fields if field not in start_data]
                
                if missing_fields:
                    print(f"❌ DB2 通知缺少字段: {missing_fields}")
                    return False
                else:
                    print("✓ DB2 任务开始通知字段完整")
            else:
                print("❌ DB2 中没有找到任务开始通知")
                return False
                
        except Exception as e:
            print(f"❌ 读取 DB2 通知失败: {e}")
            return False
        
        # 检查 DB3 中的任务结果日志
        try:
            result_logs = r_log.lrange('task_result', 0, -1)
            print(f"📥 DB3 任务结果日志数量: {len(result_logs)}")
            
            if len(result_logs) > 0:
                result_data = json.loads(result_logs[0])
                print(f"📥 DB3 任务结果日志内容:")
                print(json.dumps(result_data, indent=2, ensure_ascii=False))
                
                # 验证关键字段
                required_fields = ['job_id', 'host', 'status', 'timestamp', 'result', 'command', 'working_dir']
                missing_fields = [field for field in required_fields if field not in result_data]
                
                if missing_fields:
                    print(f"❌ DB3 结果缺少字段: {missing_fields}")
                    return False
                else:
                    print("✓ DB3 任务结果日志字段完整")
                    
                # 验证结果内容
                if 'Hello, Redis Callbacks!' in result_data.get('result', ''):
                    print("✓ DB3 结果包含预期的执行内容")
                else:
                    print("❌ DB3 结果不包含预期的执行内容")
                    return False
            else:
                print("❌ DB3 中没有找到任务结果日志")
                return False
                
        except Exception as e:
            print(f"❌ 读取 DB3 结果失败: {e}")
            return False
        
        return True
        
    finally:
        # 清理临时目录
        import shutil
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

def monitor_callbacks():
    """监控回调信息的程序"""
    print("\n📡 启动回调监控程序...")
    
    # 创建 Redis 连接
    r_ack, r_log = test_redis_connection()
    if not r_ack or not r_log:
        return
    
    try:
        while True:
            # 检查任务开始通知
            start_notifications = r_ack.lrange('task_start', 0, 0)  # 只取最新的一条
            if start_notifications:
                try:
                    start_data = json.loads(start_notifications[0])
                    print(f"\n📥 新的任务开始通知:")
                    print(f"  任务ID: {start_data.get('job_id')}")
                    print(f"  执行主机: {start_data.get('host')}")
                    print(f"  状态: {start_data.get('status')}")
                    print(f"  时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start_data.get('timestamp')))}")
                    # 删除已处理的通知
                    r_ack.lpop('task_start')
                except Exception as e:
                    print(f"处理任务开始通知时出错: {e}")
            
            # 检查任务结果日志
            result_logs = r_log.lrange('task_result', 0, 0)  # 只取最新的一条
            if result_logs:
                try:
                    result_data = json.loads(result_logs[0])
                    print(f"\n📤 新的任务结果日志:")
                    print(f"  任务ID: {result_data.get('job_id')}")
                    print(f"  执行主机: {result_data.get('host')}")
                    print(f"  状态: {result_data.get('status')}")
                    print(f"  结果长度: {len(result_data.get('result', ''))}")
                    print(f"  时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(result_data.get('timestamp')))}")
                    # 删除已处理的结果
                    r_log.lpop('task_result')
                except Exception as e:
                    print(f"处理任务结果日志时出错: {e}")
            
            time.sleep(0.5)  # 每0.5秒检查一次
            
    except KeyboardInterrupt:
        print("\n⏹️  回调监控程序已停止")

def main():
    """主测试函数"""
    print("=" * 80)
    print("🧪 Redis 回调功能验证测试")
    print("=" * 80)
    
    # 检查是否提供了命令行参数
    if len(sys.argv) > 1:
        if sys.argv[1] == 'monitor':
            # 启动监控模式
            monitor_callbacks()
            return
        elif sys.argv[1] == 'test':
            # 运行测试
            pass
        else:
            print("❌ 未知命令")
            print("用法:")
            print("  python test_redis_callbacks.py test  # 运行测试")
            print("  python test_redis_callbacks.py monitor  # 启动监控")
            return
    
    # 启动 Redis 服务器
    if not start_redis_server():
        print("❌ 无法启动 Redis 服务器，测试终止")
        return
    
    # 等待一段时间确保 Redis 服务器完全启动
    time.sleep(2)
    
    # 运行测试
    if test_runcommand_callbacks():
        print("\n🎉 所有回调功能测试通过！")
        print("✅ runcommand 函数正确地通过 DB2 和 DB3 返回了任务开始和任务结果")
    else:
        print("\n❌ 回调功能测试失败")
    
    print("\n" + "=" * 80)
    print("📋 提示:")
    print("1. 使用 'python test_redis_callbacks.py monitor' 启动实时监控")
    print("2. 在另一个终端中运行 'python test_basic.py' 或 'python send2bitjobs.py' 来观察回调")
    print("=" * 80)

if __name__ == "__main__":
    main()