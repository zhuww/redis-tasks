import os
import subprocess
import tempfile
import shutil
try:
    from rq import get_current_job
except ImportError:
    # 在非worker环境中，get_current_job可能不可用
    get_current_job = lambda: None
import socket
import multiprocessing as MP
import time
import json

# Redis相关导入
try:
    import redis
    import settings
except ImportError:
    redis = None
    settings = None

#N_thread = MP.cpu_count() - 1
#from threadit import spamit
#GPU = os.environ['CUDA_DEVICE']

def runcommand(dir, cmds):
    job = get_current_job()
    
    # 处理在没有Redis连接的情况
    if job is not None:
        job.meta['handled_by'] = socket.gethostname()
        job.save_meta()
        print('running on node ', job.meta['handled_by'])
    else:
        print('running on node (local mode): ', socket.gethostname())
    
    # Redis连接初始化
    redis_client_ack = None  # DB2: 任务开始通知
    redis_client_log = None  # DB3: 执行结果日志
    
    try:
        if redis and settings:
            # 创建DB2连接：用于发送任务开始通知
            redis_client_ack = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB_ACK
            )
            
            # 创建DB3连接：用于发送执行结果日志
            redis_client_log = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB_LOG
            )
    except Exception as e:
        print(f"⚠️  Redis连接失败: {e}")
    
    # 保存当前工作目录
    original_dir = os.getcwd()
    print('change dir to %s' % dir)
    
    # 生成任务ID
    job_id = job.id if job else f"local_{int(time.time())}_{os.getpid()}"
    
    # 发送任务开始通知到DB2
    try:
        if redis_client_ack:
            start_notification = {
                "job_id": job_id,
                "host": socket.gethostname(),
                "status": "started",
                "timestamp": int(time.time()),
                "command": cmds,
                "working_dir": dir
            }
            redis_client_ack.lpush("task_start", json.dumps(start_notification))
            print(f"📤 已发送任务开始通知到DB2: {job_id}")
    except Exception as e:
        print(f"⚠️  发送任务开始通知失败: {e}")
    
    execution_result = None
    
    try:
        os.chdir(dir)
        output = ''
        for cmd in cmds:
            #print cmd
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            output += result.stdout
            output += '\n'
        execution_result = output
        return output
    finally:
        # 确保恢复到原来的目录
        try:
            os.chdir(original_dir)
        except:
            # 如果恢复到原来的目录失败，至少切换到项目根目录
            script_dir = os.path.dirname(os.path.abspath(__file__))
            try:
                os.chdir(script_dir)
            except:
                pass
        
        # 发送执行结果到DB3
        try:
            if redis_client_log:
                result_notification = {
                    "job_id": job_id,
                    "host": socket.gethostname(),
                    "status": "completed",
                    "timestamp": int(time.time()),
                    "result": execution_result,
                    "command": cmds,
                    "working_dir": dir
                }
                redis_client_log.lpush("task_result", json.dumps(result_notification))
                print(f"📤 已发送执行结果到DB3: {job_id}")
        except Exception as e:
            print(f"⚠️  发送执行结果失败: {e}")
        
        # 关闭Redis连接
        if redis_client_ack:
            redis_client_ack.close()
        if redis_client_log:
            redis_client_log.close()



def echo(s):
    time.sleep(5)
    print(s)
    return s

