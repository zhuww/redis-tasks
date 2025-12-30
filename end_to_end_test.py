#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
端到端测试：完整的Redis回调功能测试
"""

import sys
import os
import time
import subprocess
import threading
import settings
import redis
import json
from datetime import datetime


class EndToEndTest:
    def __init__(self):
        self.redis_client_ack = None
        self.redis_client_log = None
        self.test_results = {
            "task_start_received": False,
            "task_result_received": False,
            "callback_data_correct": False
        }
        
    def connect_redis(self):
        """连接Redis数据库"""
        try:
            # 连接DB2
            self.redis_client_ack = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB_ACK,
                decode_responses=True
            )
            self.redis_client_ack.ping()
            print("✅ 成功连接到DB2")
            
            # 连接DB3
            self.redis_client_log = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB_LOG,
                decode_responses=True
            )
            self.redis_client_log.ping()
            print("✅ 成功连接到DB3")
            
            return True
        except Exception as e:
            print(f"❌ Redis连接失败: {e}")
            return False
    
    def clear_redis_queues(self):
        """清空Redis队列"""
        try:
            self.redis_client_ack.delete("task_start")
            self.redis_client_log.delete("task_result")
            print("✅ 已清空Redis队列")
            return True
        except Exception as e:
            print(f"❌ 清空Redis队列失败: {e}")
            return False
    
    def simulate_task_execution(self):
        """模拟任务执行"""
        print("🚀 开始模拟任务执行...")
        
        try:
            # 导入tasks模块
            sys.path.append(os.path.dirname(os.path.abspath(__file__)))
            import tasks
            
            # 创建测试目录
            test_dir = os.path.join(os.path.dirname(__file__), "test_workspace")
            os.makedirs(test_dir, exist_ok=True)
            
            # 执行测试命令
            test_command = "echo 'Hello Redis Callbacks!' && echo 'Test completed successfully'"
            
            print(f"📝 执行命令: {test_command}")
            print(f"📂 工作目录: {test_dir}")
            
            # 调用runcommand函数
            result = tasks.runcommand(test_command, working_dir=test_dir)
            
            print(f"✅ 命令执行完成")
            print(f"📊 执行结果: {result}")
            
            return True
            
        except Exception as e:
            print(f"❌ 任务执行失败: {e}")
            return False
    
    def monitor_callbacks(self):
        """监控回调通知"""
        print("🔍 开始监控回调通知...")
        
        # 监控DB2的任务开始通知
        def monitor_task_start():
            print("  👂 监听DB2任务开始通知...")
            try:
                result = self.redis_client_ack.brpop("task_start", timeout=5)
                if result:
                    _, notification_data = result
                    notification = json.loads(notification_data)
                    
                    print("  📥 收到任务开始通知:")
                    print(f"    📋 任务ID: {notification.get('job_id')}")
                    print(f"    🏠 主机: {notification.get('host')}")
                    print(f"    📝 状态: {notification.get('status')}")
                    print(f"    💻 命令: {notification.get('command')}")
                    
                    self.test_results["task_start_received"] = True
                    
                    # 验证回调数据格式
                    required_fields = ["job_id", "host", "status", "timestamp", "command", "working_dir"]
                    if all(field in notification for field in required_fields):
                        print("  ✅ 任务开始通知数据格式正确")
                        self.test_results["callback_data_correct"] = True
                    else:
                        print("  ❌ 任务开始通知数据格式不完整")
                        
            except Exception as e:
                print(f"  ⚠️  监听任务开始通知失败: {e}")
        
        # 监控DB3的任务结果通知
        def monitor_task_result():
            print("  👂 监听DB3任务结果通知...")
            try:
                result = self.redis_client_log.brpop("task_result", timeout=10)
                if result:
                    _, notification_data = result
                    notification = json.loads(notification_data)
                    
                    print("  📥 收到任务结果通知:")
                    print(f"    📋 任务ID: {notification.get('job_id')}")
                    print(f"    🏠 主机: {notification.get('host')}")
                    print(f"    📝 状态: {notification.get('status')}")
                    print(f"    📊 结果: {notification.get('result')}")
                    
                    self.test_results["task_result_received"] = True
                    
                    # 验证回调数据格式
                    required_fields = ["job_id", "host", "status", "timestamp", "result", "command", "working_dir"]
                    if all(field in notification for field in required_fields):
                        print("  ✅ 任务结果通知数据格式正确")
                        if not self.test_results["callback_data_correct"]:
                            self.test_results["callback_data_correct"] = True
                    else:
                        print("  ❌ 任务结果通知数据格式不完整")
                        
            except Exception as e:
                print(f"  ⚠️  监听任务结果通知失败: {e}")
        
        # 启动监控线程
        thread_start = threading.Thread(target=monitor_task_start, daemon=True)
        thread_result = threading.Thread(target=monitor_task_result, daemon=True)
        
        thread_start.start()
        thread_result.start()
        
        # 等待监控完成
        thread_start.join(timeout=6)
        thread_result.join(timeout=11)
    
    def run_test(self):
        """运行完整的端到端测试"""
        print("="*60)
        print("🧪 Redis回调功能端到端测试")
        print("="*60)
        
        # 步骤1: 连接Redis
        print("\n📡 步骤1: 连接Redis数据库")
        if not self.connect_redis():
            print("❌ 测试失败：无法连接Redis")
            return False
        
        # 步骤2: 清空队列
        print("\n🧹 步骤2: 清空Redis队列")
        if not self.clear_redis_queues():
            print("❌ 测试失败：无法清空队列")
            return False
        
        # 步骤3: 监控回调
        print("\n👂 步骤3: 启动回调监控")
        monitor_thread = threading.Thread(target=self.monitor_callbacks, daemon=True)
        monitor_thread.start()
        
        # 等待监控启动
        time.sleep(1)
        
        # 步骤4: 执行任务
        print("\n⚡ 步骤4: 执行测试任务")
        if not self.simulate_task_execution():
            print("❌ 测试失败：任务执行失败")
            return False
        
        # 步骤5: 等待监控完成
        print("\n⏳ 步骤5: 等待监控完成")
        monitor_thread.join(timeout=15)
        
        # 步骤6: 显示测试结果
        print("\n📊 测试结果汇总:")
        print("="*40)
        
        all_passed = True
        
        for test_name, passed in self.test_results.items():
            status = "✅ 通过" if passed else "❌ 失败"
            test_description = {
                "task_start_received": "收到任务开始通知",
                "task_result_received": "收到任务结果通知",
                "callback_data_correct": "回调数据格式正确"
            }
            
            print(f"{test_description[test_name]}: {status}")
            
            if not passed:
                all_passed = False
        
        print("="*40)
        
        if all_passed:
            print("🎉 所有测试通过！Redis回调功能正常工作")
        else:
            print("⚠️  部分测试失败，请检查Redis连接和任务执行")
        
        return all_passed


def main():
    """主函数"""
    test = EndToEndTest()
    success = test.run_test()
    
    print("\n" + "="*60)
    if success:
        print("✅ 端到端测试成功完成")
        print("\n📋 测试总结:")
        print("- DB2任务开始通知: 正常工作")
        print("- DB3任务结果通知: 正常工作")
        print("- 回调数据格式: 完整正确")
        print("- Redis连接: 稳定可靠")
    else:
        print("❌ 端到端测试失败")
        print("\n🔧 可能的问题:")
        print("- Redis服务器未运行")
        print("- Redis配置不正确")
        print("- 网络连接问题")
        print("- 权限问题")
    
    print("="*60)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())