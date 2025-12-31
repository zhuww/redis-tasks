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



def process_file(file_path):
    """处理.fil文件"""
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
    
    # 生成任务ID
    job_id = job.id if job else f"task_{int(time.time())}_{os.getpid()}"
    
    # 获取文件目录和文件名
    working_dir = os.path.dirname(file_path)
    file_name = os.path.basename(file_path)
    
    # 构建命令：使用process.sh脚本处理.fil文件
    command = [f"bash process.sh {file_path}"]
    
    # 发送任务开始通知到DB2
    try:
        if redis_client_ack:
            start_notification = {
                "job_id": job_id,
                "host": socket.gethostname(),
                "status": "started",
                "timestamp": int(time.time()),
                "command": command,
                "working_dir": working_dir,
                "file_name": file_name
            }
            redis_client_ack.lpush("task_start", json.dumps(start_notification))
            print(f"📤 已发送任务开始通知到DB2: {job_id}")
    except Exception as e:
        print(f"⚠️  发送任务开始通知失败: {e}")
    
    execution_result = None
    exit_code = 0
    error_message = None
    
    try:
        # 执行命令
        result = runcommand(working_dir, command)
        execution_result = result
        
        # 检查执行结果中是否包含错误信息
        if result:
            # 检查是否包含错误信息
            if "error" in result.lower() or "Error" in result:
                exit_code = 1
                error_message = "执行结果中包含错误信息"
                print(f"❌ 任务执行失败，结果中包含错误: {job_id}")
            else:
                exit_code = 0
                print(f"✅ 任务执行成功: {job_id}")
        else:
            exit_code = 0
            print(f"✅ 任务执行成功: {job_id}")
            
    except Exception as e:
        exit_code = 1
        error_message = str(e)
        execution_result = f"执行过程中发生异常: {e}"
        print(f"❌ 任务执行异常: {job_id}, 错误: {e}")
    
    # 发送执行结果到DB3
    try:
        if redis_client_log:
            result_notification = {
                "job_id": job_id,
                "host": socket.gethostname(),
                "status": "completed",
                "timestamp": int(time.time()),
                "result": {
                    "stdout": execution_result,
                    "stderr": error_message,
                    "exit_code": exit_code
                },
                "command": command,
                "working_dir": working_dir,
                "file_name": file_name,
                "has_error": exit_code != 0,
                "error_message": error_message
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
    
    return {
        "status": "success" if exit_code == 0 else "failed",
        "stdout": execution_result,
        "stderr": error_message,
        "exit_code": exit_code
    }


def echo(s):
    time.sleep(5)
    print(s)
    return s

