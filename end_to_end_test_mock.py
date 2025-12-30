#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
端到端测试（Mock版本）：完整的Redis回调功能测试
使用Mock Redis来模拟真实环境，验证回调功能
"""

import sys
import os
import time
import subprocess
import threading
import json
import socket
from datetime import datetime


# 全局变量来捕获回调数据
captured_callbacks = {
    "task_start": [],
    "task_result": []
}


# Mock Redis模块和客户端
class MockRedisList:
    """模拟Redis列表操作"""
    def __init__(self):
        self.data = []
        
    def lpush(self, key, value):
        """左侧插入"""
        self.data.append(value)
        print(f"📤 Mock Redis LPUSH {key}: {value}")
        return len(self.data)
    
    def rpop(self, timeout=0):
        """右侧弹出"""
        if self.data:
            return self.data.pop(0)
        return None
    
    def brpop(self, timeout=1):
        """阻塞右侧弹出"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.data:
                _, value = self.data.pop(0)
                return ("list", value)
            time.sleep(0.1)
        return None
    
    def delete(self, key):
        """删除"""
        self.data = []
        return True


class MockRedisClient:
    """模拟Redis客户端"""
    def __init__(self, host=None, port=None, password=None, db=None):
        self.host = host
        self.port = port
        self.password = password
        self.db = db
        self.data_store = {}
        print(f"🔗 Mock Redis Client连接 - Host:{host}, Port:{port}, DB:{db}")
    
    def ping(self):
        """模拟ping命令"""
        print(f"✅ Mock Redis Ping成功 - DB{self.db}")
        return True
    
    def lpush(self, key, value):
        """左侧插入到列表"""
        if key not in self.data_store:
            self.data_store[key] = MockRedisList()
        
        # 捕获回调数据
        if key == "task_start":
            try:
                callback_data = json.loads(value)
                captured_callbacks["task_start"].append(callback_data)
                print(f"📥 捕获到任务开始通知: {callback_data.get('job_id', 'Unknown')}")
            except:
                pass
        elif key == "task_result":
            try:
                callback_data = json.loads(value)
                captured_callbacks["task_result"].append(callback_data)
                print(f"📥 捕获到任务结果通知: {callback_data.get('job_id', 'Unknown')}")
            except:
                pass
        
        return self.data_store[key].lpush(key, value)
    
    def brpop(self, key, timeout=1):
        """阻塞弹出"""
        if key in self.data_store:
            return self.data_store[key].brpop(timeout)
        return None
    
    def delete(self, key):
        """删除键"""
        if key in self.data_store:
            del self.data_store[key]
            return True
        return False
    
    def close(self):
        """关闭连接"""
        print(f"🔌 Mock Redis Client关闭 - DB{self.db}")
    
    def hmset(self, key, mapping):
        """设置哈希表"""
        if key not in self.data_store:
            self.data_store[key] = {}
        self.data_store[key].update(mapping)
        return True


class MockRedisModule:
    """模拟redis模块"""
    ConnectionError = Exception
    
    class Redis:
        def __init__(self, host=None, port=None, password=None, db=None):
            # 不返回实例，而是作为实例方法
            self._client = MockRedisClient(host, port, password, db)
        
        def __getattr__(self, name):
            # 将所有方法调用代理到客户端
            return getattr(self._client, name)


def mock_redis_module():
    """替换真实的redis模块为mock版本"""
    sys.modules['redis'] = MockRedisModule()


def simulate_server_monitoring():
    """模拟服务器端监控回调"""
    print("\n🎯 模拟服务器端监控回调通知...")
    print("="*50)
    
    # 监控任务开始通知
    def monitor_task_start():
        print("👂 监听DB2任务开始通知...")
        time.sleep(0.5)  # 等待通知到达
        
        if captured_callbacks["task_start"]:
            notification = captured_callbacks["task_start"][-1]
            print("\n📥 收到任务开始通知:")
            print(f"  📋 任务ID: {notification.get('job_id', 'Unknown')}")
            print(f"  🏠 主机: {notification.get('host', 'Unknown')}")
            print(f"  📝 状态: {notification.get('status', 'Unknown')}")
            print(f"  ⏰ 时间戳: {notification.get('timestamp', 'Unknown')}")
            print(f"  💻 命令: {notification.get('command', 'Unknown')}")
            print(f"  📂 目录: {notification.get('working_dir', 'Unknown')}")
        else:
            print("  ⚠️  未收到任务开始通知")
    
    # 监控任务结果通知
    def monitor_task_result():
        print("👂 监听DB3任务结果通知...")
        time.sleep(2)  # 等待任务执行完成
        
        if captured_callbacks["task_result"]:
            notification = captured_callbacks["task_result"][-1]
            print("\n📥 收到任务结果通知:")
            print(f"  📋 任务ID: {notification.get('job_id', 'Unknown')}")
            print(f"  🏠 主机: {notification.get('host', 'Unknown')}")
            print(f"  📝 状态: {notification.get('status', 'Unknown')}")
            print(f"  ⏰ 时间戳: {notification.get('timestamp', 'Unknown')}")
            print(f"  📊 结果: {notification.get('result', 'Unknown')}")
            print(f"  💻 命令: {notification.get('command', 'Unknown')}")
            print(f"  📂 目录: {notification.get('working_dir', 'Unknown')}")
        else:
            print("  ⚠️  未收到任务结果通知")
    
    # 启动监控线程
    thread_start = threading.Thread(target=monitor_task_start, daemon=True)
    thread_result = threading.Thread(target=monitor_task_result, daemon=True)
    
    thread_start.start()
    thread_result.start()
    
    # 等待监控完成
    thread_start.join()
    thread_result.join()


def test_runcommand_with_callbacks():
    """测试runcommand函数的回调功能"""
    print("\n⚡ 测试runcommand回调功能...")
    print("="*50)
    
    # 清空捕获的回调数据
    captured_callbacks["task_start"].clear()
    captured_callbacks["task_result"].clear()
    
    # 添加mock路径
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    try:
        # 替换redis模块
        mock_redis_module()
        
        # 导入tasks模块
        import tasks
        
        # 创建测试目录
        test_dir = os.path.join(os.path.dirname(__file__), "test_workspace")
        os.makedirs(test_dir, exist_ok=True)
        
        # 执行测试命令
        test_command = 'echo "Hello Redis Callbacks!" && echo "Test completed successfully"'
        
        print(f"📝 执行命令: {test_command}")
        print(f"📂 工作目录: {test_dir}")
        
        # 调用runcommand函数
        result = tasks.runcommand(test_dir, test_command)
        
        print(f"\n✅ 命令执行完成")
        print(f"📊 执行结果: {result}")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # 清理测试目录
        try:
            if os.path.exists(test_dir):
                import shutil
                shutil.rmtree(test_dir)
                print(f"🧹 已清理测试目录: {test_dir}")
        except:
            pass


def validate_callback_data():
    """验证回调数据格式"""
    print("\n🔍 验证回调数据格式...")
    print("="*50)
    
    validation_results = {
        "task_start_valid": False,
        "task_result_valid": False,
        "data_completeness": False
    }
    
    # 验证任务开始通知
    if captured_callbacks["task_start"]:
        start_notification = captured_callbacks["task_start"][-1]
        required_fields = ["job_id", "host", "status", "timestamp", "command", "working_dir"]
        
        missing_fields = [field for field in required_fields if field not in start_notification]
        
        if not missing_fields:
            print("✅ 任务开始通知格式正确")
            validation_results["task_start_valid"] = True
            
            print("  📋 字段验证:")
            for field in required_fields:
                value = start_notification[field]
                if field == "timestamp":
                    readable_time = datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")
                    print(f"    {field}: {value} ({readable_time})")
                else:
                    print(f"    {field}: {value}")
        else:
            print(f"❌ 任务开始通知缺少字段: {missing_fields}")
    else:
        print("❌ 未收到任务开始通知")
    
    # 验证任务结果通知
    if captured_callbacks["task_result"]:
        result_notification = captured_callbacks["task_result"][-1]
        required_fields = ["job_id", "host", "status", "timestamp", "result", "command", "working_dir"]
        
        missing_fields = [field for field in required_fields if field not in result_notification]
        
        if not missing_fields:
            print("✅ 任务结果通知格式正确")
            validation_results["task_result_valid"] = True
            
            print("  📋 字段验证:")
            for field in required_fields:
                value = result_notification[field]
                if field == "timestamp":
                    readable_time = datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")
                    print(f"    {field}: {value} ({readable_time})")
                elif field == "result":
                    print(f"    {field}: 包含stdout和stderr数据")
                else:
                    print(f"    {field}: {value}")
        else:
            print(f"❌ 任务结果通知缺少字段: {missing_fields}")
    else:
        print("❌ 未收到任务结果通知")
    
    # 验证数据完整性
    if validation_results["task_start_valid"] and validation_results["task_result_valid"]:
        # 检查数据一致性
        start_data = captured_callbacks["task_start"][-1]
        result_data = captured_callbacks["task_result"][-1]
        
        consistent_fields = ["job_id", "host", "command", "working_dir"]
        inconsistent_fields = []
        
        for field in consistent_fields:
            if start_data.get(field) != result_data.get(field):
                inconsistent_fields.append(field)
        
        if not inconsistent_fields:
            print("✅ 任务开始和结果通知数据一致")
            validation_results["data_completeness"] = True
        else:
            print(f"❌ 任务开始和结果通知数据不一致: {inconsistent_fields}")
    
    return validation_results


def run_complete_test():
    """运行完整的端到端测试"""
    print("="*60)
    print("🧪 Redis回调功能端到端测试 (Mock版本)")
    print("="*60)
    
    # 步骤1: 模拟服务器端监控
    print("\n🎯 步骤1: 启动服务器端监控")
    simulate_server_monitoring()
    
    # 步骤2: 测试runcommand回调功能
    print("\n⚡ 步骤2: 测试runcommand回调功能")
    success = test_runcommand_with_callbacks()
    
    if not success:
        print("❌ 测试失败：runcommand执行失败")
        return False
    
    # 步骤3: 验证回调数据
    print("\n🔍 步骤3: 验证回调数据")
    validation_results = validate_callback_data()
    
    # 步骤4: 显示测试结果
    print("\n📊 测试结果汇总:")
    print("="*40)
    
    all_passed = True
    
    test_descriptions = {
        "task_start_valid": "任务开始通知格式",
        "task_result_valid": "任务结果通知格式", 
        "data_completeness": "数据一致性"
    }
    
    for test_name, passed in validation_results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{test_descriptions[test_name]}: {status}")
        
        if not passed:
            all_passed = False
    
    # 检查是否收到回调数据
    callbacks_received = len(captured_callbacks["task_start"]) > 0 and len(captured_callbacks["task_result"]) > 0
    callbacks_status = "✅ 已接收" if callbacks_received else "❌ 未接收"
    print(f"回调数据接收: {callbacks_status}")
    
    if not callbacks_received:
        all_passed = False
    
    print("="*40)
    
    return all_passed and callbacks_received


def main():
    """主函数"""
    success = run_complete_test()
    
    print("\n" + "="*60)
    if success:
        print("🎉 所有测试通过！Redis回调功能正常工作")
        print("\n📋 功能验证结果:")
        print("- ✅ DB2任务开始通知: 正常工作")
        print("- ✅ DB3任务结果通知: 正常工作") 
        print("- ✅ 回调数据格式: 完整正确")
        print("- ✅ 数据一致性: 验证通过")
        print("- ✅ Mock Redis环境: 运行稳定")
    else:
        print("❌ 部分测试失败")
        print("\n🔧 可能的问题:")
        print("- 回调通知发送失败")
        print("- 数据格式不完整")
        print("- 任务执行异常")
    
    print("="*60)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())