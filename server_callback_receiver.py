#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Redis回调接收服务器端示例
监听DB2的任务开始通知和DB3的任务结果通知
"""

import redis
import json
import time
import threading
from datetime import datetime
import settings


class CallbackReceiver:
    def __init__(self):
        self.redis_client_ack = None
        self.redis_client_log = None
        self.running = False
        
    def connect_redis(self):
        """连接Redis数据库"""
        try:
            # 连接DB2用于接收任务开始通知
            self.redis_client_ack = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB_ACK,
                decode_responses=True
            )
            self.redis_client_ack.ping()
            print("✅ 成功连接到DB2 (任务开始通知)")
            
            # 连接DB3用于接收任务结果通知
            self.redis_client_log = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB_LOG,
                decode_responses=True
            )
            self.redis_client_log.ping()
            print("✅ 成功连接到DB3 (任务结果通知)")
            
            return True
        except Exception as e:
            print(f"❌ Redis连接失败: {e}")
            return False
    
    def listen_task_start(self):
        """监听DB2的任务开始通知"""
        print("🔍 开始监听DB2的任务开始通知...")
        
        while self.running:
            try:
                # 从队列右侧阻塞弹出 (BLPOP)
                result = self.redis_client_ack.brpop("task_start", timeout=1)
                
                if result:
                    _, notification_data = result
                    notification = json.loads(notification_data)
                    
                    # 解析通知数据
                    job_id = notification.get("job_id", "未知")
                    host = notification.get("host", "未知")
                    status = notification.get("status", "未知")
                    timestamp = notification.get("timestamp", 0)
                    command = notification.get("command", "未知")
                    working_dir = notification.get("working_dir", "未知")
                    
                    # 格式化时间
                    readable_time = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
                    
                    # 显示任务开始通知
                    print("\n" + "="*60)
                    print("📥 收到任务开始通知 (DB2)")
                    print("="*60)
                    print(f"📋 任务ID: {job_id}")
                    print(f"🏠 执行主机: {host}")
                    print(f"📝 任务状态: {status}")
                    print(f"⏰ 开始时间: {readable_time}")
                    print(f"🗂️  工作目录: {working_dir}")
                    print(f"💻 执行命令: {command}")
                    print("="*60)
                    
            except json.JSONDecodeError as e:
                print(f"⚠️  JSON解析错误: {e}")
            except Exception as e:
                if self.running:
                    print(f"❌ 监听任务开始通知时出错: {e}")
                break
    
    def listen_task_result(self):
        """监听DB3的任务结果通知"""
        print("🔍 开始监听DB3的任务结果通知...")
        
        while self.running:
            try:
                # 从队列右侧阻塞弹出 (BLPOP)
                result = self.redis_client_log.brpop("task_result", timeout=1)
                
                if result:
                    _, notification_data = result
                    notification = json.loads(notification_data)
                    
                    # 解析通知数据
                    job_id = notification.get("job_id", "未知")
                    host = notification.get("host", "未知")
                    status = notification.get("status", "未知")
                    timestamp = notification.get("timestamp", 0)
                    result_data = notification.get("result", {})
                    command = notification.get("command", "未知")
                    working_dir = notification.get("working_dir", "未知")
                    
                    # 格式化时间
                    readable_time = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
                    
                    # 显示任务结果通知
                    print("\n" + "="*60)
                    print("📥 收到任务结果通知 (DB3)")
                    print("="*60)
                    print(f"📋 任务ID: {job_id}")
                    print(f"🏠 执行主机: {host}")
                    print(f"📝 任务状态: {status}")
                    print(f"⏰ 完成时间: {readable_time}")
                    print(f"🗂️  工作目录: {working_dir}")
                    print(f"💻 执行命令: {command}")
                    print("-"*60)
                    print("📊 执行结果:")
                    if isinstance(result_data, dict):
                        for key, value in result_data.items():
                            if key in ['stdout', 'stderr']:
                                print(f"  {key}:")
                                print(f"    {value}")
                            else:
                                print(f"  {key}: {value}")
                    else:
                        print(f"  结果: {result_data}")
                    print("="*60)
                    
            except json.JSONDecodeError as e:
                print(f"⚠️  JSON解析错误: {e}")
            except Exception as e:
                if self.running:
                    print(f"❌ 监听任务结果通知时出错: {e}")
                break
    
    def start_listening(self):
        """启动监听服务"""
        print("🚀 启动Redis回调接收服务器...")
        
        if not self.connect_redis():
            print("❌ 无法连接到Redis，服务器启动失败")
            return False
        
        self.running = True
        
        # 创建两个线程分别监听DB2和DB3
        thread_start = threading.Thread(target=self.listen_task_start, daemon=True)
        thread_result = threading.Thread(target=self.listen_task_result, daemon=True)
        
        thread_start.start()
        thread_result.start()
        
        print("✅ 服务器已启动，正在监听回调通知...")
        print("按 Ctrl+C 停止服务器")
        
        try:
            # 保持主线程运行
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 收到停止信号，正在关闭服务器...")
        
        self.running = False
        self.cleanup()
        return True
    
    def cleanup(self):
        """清理资源"""
        print("🧹 清理Redis连接...")
        if self.redis_client_ack:
            self.redis_client_ack.close()
        if self.redis_client_log:
            self.redis_client_log.close()
        print("✅ 服务器已关闭")


def main():
    """主函数"""
    print("="*60)
    print("🎯 Redis回调接收服务器")
    print("="*60)
    print("功能说明:")
    print("- 监听DB2的任务开始通知")
    print("- 监听DB3的任务结果通知")
    print("- 实时显示任务执行状态")
    print("="*60)
    
    receiver = CallbackReceiver()
    receiver.start_listening()


if __name__ == "__main__":
    main()