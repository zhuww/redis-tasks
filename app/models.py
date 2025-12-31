# 数据模型文件

import time
import json
from app import redis_conn
from flask import current_app as app


class Task:
    """任务数据模型"""
    
    def __init__(self, task_id, file_path, file_name, status='pending', 
                 submit_time=None, start_time=None, end_time=None, 
                 client_id=None, error_message=None, retries=0, priority=0):
        """初始化任务对象"""
        self.task_id = task_id
        self.file_path = file_path
        self.file_name = file_name
        self.status = status
        self.submit_time = submit_time or time.time()
        self.start_time = start_time
        self.end_time = end_time
        self.client_id = client_id
        self.error_message = error_message
        self.retries = retries
        self.priority = priority
    
    def to_dict(self):
        """将任务对象转换为字典"""
        return {
            'task_id': self.task_id,
            'file_path': self.file_path,
            'file_name': self.file_name,
            'status': self.status,
            'submit_time': self.submit_time,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'client_id': self.client_id,
            'error_message': self.error_message,
            'retries': self.retries,
            'priority': self.priority
        }
    
    def save(self):
        """将任务保存到Redis"""
        # 使用Redis哈希存储任务状态
        task_data = self.to_dict()
        
        # 连接到DB2用于存储任务状态
        redis_status = redis_conn.connection_pool.connection_kwargs.copy()
        redis_status['db'] = app.config['REDIS_DB_TASK_STATUS']
        r_status = redis_conn.__class__(**redis_status)
        
        try:
            r_status.hset(f"task:{self.task_id}", mapping=task_data)
            return True
        except Exception as e:
            app.logger.error(f"保存任务失败: {e}")
            return False
        finally:
            r_status.close()
    
    @classmethod
    def get(cls, task_id):
        """从Redis获取任务"""
        # 连接到DB2用于存储任务状态
        redis_status = redis_conn.connection_pool.connection_kwargs.copy()
        redis_status['db'] = app.config['REDIS_DB_TASK_STATUS']
        r_status = redis_conn.__class__(**redis_status)
        
        try:
            task_data = r_status.hgetall(f"task:{task_id}")
            if not task_data:
                return None
            
            # 转换数据类型
            task_data['retries'] = int(task_data.get('retries', 0))
            task_data['priority'] = int(task_data.get('priority', 0))
            task_data['submit_time'] = float(task_data.get('submit_time', 0))
            task_data['start_time'] = float(task_data.get('start_time', 0)) if task_data.get('start_time') else None
            task_data['end_time'] = float(task_data.get('end_time', 0)) if task_data.get('end_time') else None
            
            return cls(**task_data)
        except Exception as e:
            app.logger.error(f"获取任务失败: {e}")
            return None
        finally:
            r_status.close()
    
    @classmethod
    def get_all(cls, status=None, page=1, per_page=20):
        """获取所有任务，支持分页和状态过滤"""
        # 连接到DB2用于存储任务状态
        redis_status = redis_conn.connection_pool.connection_kwargs.copy()
        redis_status['db'] = app.config['REDIS_DB_TASK_STATUS']
        r_status = redis_conn.__class__(**redis_status)
        
        try:
            # 获取所有任务键
            all_task_keys = r_status.keys("task:*")
            
            # 遍历所有任务
            tasks = []
            for key in all_task_keys:
                task_data = r_status.hgetall(key)
                if not task_data:
                    continue
                
                # 转换数据类型
                task_data['retries'] = int(task_data.get('retries', 0))
                task_data['priority'] = int(task_data.get('priority', 0))
                task_data['submit_time'] = float(task_data.get('submit_time', 0))
                task_data['start_time'] = float(task_data.get('start_time', 0)) if task_data.get('start_time') else None
                task_data['end_time'] = float(task_data.get('end_time', 0)) if task_data.get('end_time') else None
                
                task = cls(**task_data)
                
                # 状态过滤
                if status and task.status != status:
                    continue
                
                tasks.append(task)
            
            # 按提交时间降序排序
            tasks.sort(key=lambda x: x.submit_time, reverse=True)
            
            # 分页
            start = (page - 1) * per_page
            end = start + per_page
            paginated_tasks = tasks[start:end]
            
            return paginated_tasks, len(tasks)
        except Exception as e:
            app.logger.error(f"获取任务列表失败: {e}")
            return [], 0
        finally:
            r_status.close()
    
    @classmethod
    def update_status(cls, task_id, status, error_message=None):
        """更新任务状态"""
        # 获取任务
        task = cls.get(task_id)
        if not task:
            return False
        
        # 更新状态
        task.status = status
        task.error_message = error_message
        
        # 更新时间
        if status == 'running':
            task.start_time = time.time()
        elif status in ['success', 'failed']:
            task.end_time = time.time()
        
        # 保存更新
        return task.save()
    
    def resubmit(self):
        """重新提交任务"""
        # 更新任务状态
        self.status = 'pending'
        self.start_time = None
        self.end_time = None
        self.client_id = None
        self.error_message = None
        self.retries += 1
        
        # 保存更新
        return self.save()
    
    def delete(self):
        """删除任务"""
        # 连接到DB2用于存储任务状态
        redis_status = redis_conn.connection_pool.connection_kwargs.copy()
        redis_status['db'] = app.config['REDIS_DB_TASK_STATUS']
        r_status = redis_conn.__class__(**redis_status)
        
        # 连接到DB3用于存储日志
        redis_log = redis_conn.connection_pool.connection_kwargs.copy()
        redis_log['db'] = app.config['REDIS_DB_LOG']
        r_log = redis_conn.__class__(**redis_log)
        
        try:
            # 删除任务状态
            r_status.delete(f"task:{self.task_id}")
            
            # 删除任务日志
            r_log.delete(f"task:{self.task_id}:logs")
            
            return True
        except Exception as e:
            app.logger.error(f"删除任务失败: {e}")
            return False
        finally:
            r_status.close()
            r_log.close()


class Log:
    """日志数据模型"""
    
    def __init__(self, log_id, task_id, timestamp, level, message, client_id=None):
        """初始化日志对象"""
        self.log_id = log_id
        self.task_id = task_id
        self.timestamp = timestamp
        self.level = level
        self.message = message
        self.client_id = client_id
    
    def to_dict(self):
        """将日志对象转换为字典"""
        return {
            'log_id': self.log_id,
            'task_id': self.task_id,
            'timestamp': self.timestamp,
            'level': self.level,
            'message': self.message,
            'client_id': self.client_id
        }
    
    def save(self):
        """将日志保存到Redis"""
        # 连接到DB3用于存储日志
        redis_log = redis_conn.connection_pool.connection_kwargs.copy()
        redis_log['db'] = app.config['REDIS_DB_LOG']
        r_log = redis_conn.__class__(**redis_log)
        
        try:
            # 使用Redis列表存储日志
            log_data = self.to_dict()
            r_log.lpush(f"task:{self.task_id}:logs", json.dumps(log_data))
            return True
        except Exception as e:
            app.logger.error(f"保存日志失败: {e}")
            return False
        finally:
            r_log.close()
    
    @classmethod
    def get_by_task(cls, task_id, limit=100, offset=0):
        """获取指定任务的日志"""
        # 连接到DB3用于存储日志
        redis_log = redis_conn.connection_pool.connection_kwargs.copy()
        redis_log['db'] = app.config['REDIS_DB_LOG']
        r_log = redis_conn.__class__(**redis_log)
        
        try:
            # 获取日志列表
            all_logs = r_log.lrange(f"task:{task_id}:logs", offset, limit + offset - 1)
            
            # 解析日志
            logs = []
            for log_json in all_logs:
                log_data = json.loads(log_json)
                logs.append(cls(**log_data))
            
            # 按时间戳降序排序
            logs.sort(key=lambda x: x.timestamp, reverse=True)
            
            return logs, len(all_logs)
        except Exception as e:
            app.logger.error(f"获取日志失败: {e}")
            return [], 0
        finally:
            r_log.close()
    
    @classmethod
    def add_log(cls, task_id, level, message, client_id=None):
        """添加日志记录"""
        log_id = f"log_{int(time.time() * 1000)}"
        log = cls(log_id, task_id, time.time(), level, message, client_id)
        return log.save()


class TaskStats:
    """任务统计模型"""
    
    @staticmethod
    def get_stats():
        """获取任务统计信息"""
        # 连接到DB2用于存储任务状态
        redis_status = redis_conn.connection_pool.connection_kwargs.copy()
        redis_status['db'] = app.config['REDIS_DB_TASK_STATUS']
        r_status = redis_conn.__class__(**redis_status)
        
        try:
            # 获取所有任务键
            all_task_keys = r_status.keys("task:*")
            
            # 初始化统计数据
            stats = {
                'pending': 0,
                'running': 0,
                'success': 0,
                'failed': 0
            }
            
            # 遍历所有任务
            for key in all_task_keys:
                status = r_status.hget(key, 'status')
                if status in stats:
                    stats[status] += 1
            
            return stats
        except Exception as e:
            app.logger.error(f"获取任务统计失败: {e}")
            return {
                'pending': 0,
                'running': 0,
                'success': 0,
                'failed': 0
            }
        finally:
            r_status.close()
    
    @staticmethod
    def update_stats():
        """更新任务统计信息"""
        stats = TaskStats.get_stats()
        
        # 连接到DB2用于存储任务状态
        redis_status = redis_conn.connection_pool.connection_kwargs.copy()
        redis_status['db'] = app.config['REDIS_DB_TASK_STATUS']
        r_status = redis_conn.__class__(**redis_status)
        
        try:
            # 保存统计数据
            for status, count in stats.items():
                r_status.set(f"stats:{status}", count)
            
            return True
        except Exception as e:
            app.logger.error(f"更新任务统计失败: {e}")
            return False
        finally:
            r_status.close()
    
    @staticmethod
    def get_saved_stats():
        """获取保存的任务统计信息"""
        # 连接到DB2用于存储任务状态
        redis_status = redis_conn.connection_pool.connection_kwargs.copy()
        redis_status['db'] = app.config['REDIS_DB_TASK_STATUS']
        r_status = redis_conn.__class__(**redis_status)
        
        try:
            stats = {
                'pending': int(r_status.get(f"stats:pending", 0) or 0),
                'running': int(r_status.get(f"stats:running", 0) or 0),
                'success': int(r_status.get(f"stats:success", 0) or 0),
                'failed': int(r_status.get(f"stats:failed", 0) or 0)
            }
            
            return stats
        except Exception as e:
            app.logger.error(f"获取保存的任务统计失败: {e}")
            return {
                'pending': 0,
                'running': 0,
                'success': 0,
                'failed': 0
            }
        finally:
            r_status.close()
