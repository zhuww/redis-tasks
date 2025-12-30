#!/usr/bin/env python3
"""
Redis 回调功能验证测试（简化版）
不依赖真实的 Redis 服务器，直接测试回调逻辑
"""

import os
import sys
import time
import json
import threading

# 添加当前目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import settings
import tasks

# 模拟 Redis 功能
class MockRedis:
    def __init__(self):
        self.data_stores = {
            2: {'task_start': []},  # DB2: 任务开始通知
            3: {'task_result': []},  # DB3: 任务结果日志
        }
    
    def get_redis_client(self, db_num):
        """获取指定数据库的模拟 Redis 客户端"""
        return MockRedisClient(self.data_stores[db_num])

class MockRedisClient:
    def __init__(self, data_store):
        self.data_store = data_store
        self.connected = True
    
    def ping(self):
        """模拟 ping 命令"""
        if self.connected:
            return True
        else:
            raise redis.ConnectionError("Mock Redis not connected")
    
    def lpush(self, key, value):
        """模拟 LPUSH 命令"""
        if key not in self.data_store:
            self.data_store[key] = []
        
        # 解析 JSON 值
        try:
            if isinstance(value, str):
                json_value = json.loads(value)
            else:
                json_value = value
        except json.JSONDecodeError:
            json_value = value
        
        self.data_store[key].append(json_value)
        print(f"📤 Mock Redis: 添加到 {key}: {json_value}")
        return len(self.data_store[key])
    
    def lrange(self, key, start, end):
        """模拟 LRANGE 命令"""
        if key not in self.data_store:
            return []
        return self.data_store[key][start:end+1] if end != -1 else self.data_store[key][start:]
    
    def delete(self, key):
        """模拟 DELETE 命令"""
        if key in self.data_store:
            del self.data_store[key]
            return 1
        return 0
    
    def close(self):
        """关闭连接"""
        self.connected = False

# 全局模拟 Redis 实例
mock_redis = MockRedis()

# 替换 redis 模块的导入（用于测试）
class MockRedisModule:
    def __init__(self):
        self.ConnectionError = Exception
    
    class Redis:
        def __init__(self, host=None, port=None, password=None, db=None):
            print(f"🔌 Mock Redis 连接: host={host}, port={port}, db={db}")
            self.mock_client = mock_redis.get_redis_client(db)
        
        def ping(self):
            return self.mock_client.ping()
        
        def lpush(self, key, value):
            return self.mock_client.lpush(key, value)
        
        def lrange(self, key, start, end):
            return self.mock_client.lrange(key, start, end)
        
        def delete(self, key):
            return self.mock_client.delete(key)
        
        def close(self):
            return self.mock_client.close()

# 替换 redis 模块
sys.modules['redis'] = MockRedisModule()

# 重新导入 settings 以确保修改生效
if 'settings' in sys.modules:
    del sys.modules['settings']
import settings

def test_runcommand_callbacks():
    """测试 runcommand 函数的回调功能"""
    print("🧪 测试 runcommand 回调功能...")
    
    # 清空模拟 Redis 数据
    mock_redis.data_stores[2]['task_start'] = []
    mock_redis.data_stores[3]['task_result'] = []
    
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
        
        # 检查 DB2 中的任务开始通知
        start_notifications = mock_redis.data_stores[2]['task_start']
        print(f"📥 DB2 任务开始通知数量: {len(start_notifications)}")
        
        if len(start_notifications) > 0:
            start_data = start_notifications[0]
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
        
        # 检查 DB3 中的任务结果日志
        result_logs = mock_redis.data_stores[3]['task_result']
        print(f"📥 DB3 任务结果日志数量: {len(result_logs)}")
        
        if len(result_logs) > 0:
            result_data = result_logs[0]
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
        
        return True
        
    finally:
        # 清理临时目录
        import shutil
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)

def monitor_callbacks():
    """监控回调信息的程序"""
    print("📡 启动回调监控程序...")
    
    try:
        while True:
            # 检查任务开始通知
            start_notifications = mock_redis.data_stores[2]['task_start']
            if start_notifications:
                start_data = start_notifications[0]
                print(f"\n📥 新的任务开始通知:")
                print(f"  任务ID: {start_data.get('job_id')}")
                print(f"  执行主机: {start_data.get('host')}")
                print(f"  状态: {start_data.get('status')}")
                print(f"  时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start_data.get('timestamp')))}")
                # 删除已处理的通知
                mock_redis.data_stores[2]['task_start'].remove(start_data)
            
            # 检查任务结果日志
            result_logs = mock_redis.data_stores[3]['task_result']
            if result_logs:
                result_data = result_logs[0]
                print(f"\n📤 新的任务结果日志:")
                print(f"  任务ID: {result_data.get('job_id')}")
                print(f"  执行主机: {result_data.get('host')}")
                print(f"  状态: {result_data.get('status')}")
                print(f"  结果长度: {len(result_data.get('result', ''))}")
                print(f"  时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(result_data.get('timestamp')))}")
                # 删除已处理的结果
                mock_redis.data_stores[3]['task_result'].remove(result_data)
            
            time.sleep(1)  # 每1秒检查一次
            
    except KeyboardInterrupt:
        print("\n⏹️  回调监控程序已停止")

def main():
    """主测试函数"""
    print("=" * 80)
    print("🧪 Redis 回调功能验证测试（模拟模式）")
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
            print("  python test_callbacks_simple.py test  # 运行测试")
            print("  python test_callbacks_simple.py monitor  # 启动监控")
            return
    
    # 运行测试
    if test_runcommand_callbacks():
        print("\n🎉 所有回调功能测试通过！")
        print("✅ runcommand 函数正确地通过 DB2 和 DB3 返回了任务开始和任务结果")
    else:
        print("\n❌ 回调功能测试失败")
    
    print("\n" + "=" * 80)
    print("📋 提示:")
    print("1. 使用 'python test_callbacks_simple.py monitor' 启动实时监控")
    print("2. 可以在另一个终端中多次运行 'python test_callbacks_simple.py test' 来观察回调")
    print("=" * 80)

if __name__ == "__main__":
    main()