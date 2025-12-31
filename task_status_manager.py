#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
任务状态管理脚本：用于监听Redis中的任务结果通知，并更新任务状态
"""

import redis
import json
import time
import settings


class TaskStatusManager:
    """任务状态管理类"""
    
    def __init__(self):
        """初始化"""
        # 连接Redis数据库
        self.redis_client_ack = None  # DB2: 任务状态存储
        self.redis_client_log = None  # DB3: 任务结果通知
        
        self.connect_redis()
    
    def connect_redis(self):
        """连接Redis"""
        try:
            # 连接DB2：用于任务状态存储
            self.redis_client_ack = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB_ACK,
                decode_responses=True
            )
            self.redis_client_ack.ping()
            print("✅ 成功连接到DB2 (任务状态存储)")
            
            # 连接DB3：用于任务结果通知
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
    
    def update_task_status(self, notification):
        """更新任务状态"""
        try:
            # 获取任务ID
            task_id = notification.get("job_id")
            if not task_id:
                print("⚠️  通知中缺少任务ID")
                return False
            
            # 获取任务状态
            result = notification.get("result", {})
            exit_code = result.get("exit_code", 0)
            stdout = result.get("stdout", "")
            stderr = result.get("stderr", "")
            error_message = notification.get("error_message", stderr)
            
            # 分析日志中的错误信息
            has_error = False
            if exit_code != 0:
                has_error = True
            elif "error" in stdout.lower() or "Error" in stdout:
                has_error = True
            elif stderr:
                has_error = True
            
            # 确定任务状态
            status = "failed" if has_error else "success"
            
            # 更新任务状态到DB2
            task_data = {
                "status": status,
                "end_time": time.time(),
                "client_id": notification.get("host", "unknown"),
                "error_message": error_message
            }
            
            # 如果是失败状态，检查是否有重试次数
            current_task = self.redis_client_ack.hgetall(f"task:{task_id}")
            if current_task:
                # 更新重试次数
                retries = int(current_task.get("retries", 0))
                task_data["retries"] = retries
            
            # 保存任务状态
            self.redis_client_ack.hset(f"task:{task_id}", mapping=task_data)
            
            # 更新任务统计
            self.update_stats()
            
            print(f"✅ 已更新任务状态: {task_id} -> {status}")
            return True
            
        except Exception as e:
            print(f"❌ 更新任务状态失败: {e}")
            return False
    
    def update_stats(self):
        """更新任务统计"""
        try:
            # 获取所有任务键
            all_task_keys = self.redis_client_ack.keys("task:*")
            
            # 初始化统计数据
            stats = {
                "pending": 0,
                "running": 0,
                "success": 0,
                "failed": 0
            }
            
            # 遍历所有任务
            for key in all_task_keys:
                status = self.redis_client_ack.hget(key, "status")
                if status in stats:
                    stats[status] += 1
            
            # 保存统计数据
            for status, count in stats.items():
                self.redis_client_ack.set(f"stats:{status}", count)
            
            print(f"📊 已更新任务统计: {stats}")
            return True
            
        except Exception as e:
            print(f"❌ 更新任务统计失败: {e}")
            return False
    
    def listen_task_results(self):
        """监听任务结果通知"""
        print("🔍 开始监听任务结果通知...")
        
        while True:
            try:
                # 从队列右侧阻塞弹出 (BLPOP)
                result = self.redis_client_log.brpop("task_result", timeout=1)
                
                if result:
                    _, notification_data = result
                    notification = json.loads(notification_data)
                    
                    print(f"\n📥 收到任务结果通知: {notification.get('job_id')}")
                    
                    # 更新任务状态
                    self.update_task_status(notification)
                    
            except json.JSONDecodeError as e:
                print(f"⚠️  JSON解析错误: {e}")
            except Exception as e:
                print(f"❌ 监听任务结果通知时出错: {e}")
                
                # 重新连接Redis
                if not self.connect_redis():
                    print("⚠️  无法重新连接Redis，将在5秒后重试...")
                    time.sleep(5)
    
    def start(self):
        """启动任务状态管理服务"""
        print("🚀 启动任务状态管理服务...")
        
        if not self.connect_redis():
            print("❌ 无法连接到Redis，服务启动失败")
            return False
        
        try:
            self.listen_task_results()
            return True
        except KeyboardInterrupt:
            print("\n🛑 收到停止信号，正在关闭服务...")
            self.cleanup()
            return True
        except Exception as e:
            print(f"❌ 服务运行出错: {e}")
            self.cleanup()
            return False
    
    def cleanup(self):
        """清理资源"""
        print("🧹 清理资源...")
        
        # 关闭Redis连接
        if self.redis_client_ack:
            self.redis_client_ack.close()
        if self.redis_client_log:
            self.redis_client_log.close()
        
        print("✅ 服务已关闭")


if __name__ == "__main__":
    """主函数"""
    manager = TaskStatusManager()
    manager.start()
