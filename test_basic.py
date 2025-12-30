#!/usr/bin/env python3
"""
简单的Redis Queue系统基本功能测试程序
测试Redis连接、队列操作、任务执行等基本功能
"""

import time
import os
import tempfile
import redis
from rq import Queue
from rq.job import Job
import tasks
from settings import *

def test_redis_connection():
    """测试Redis连接"""
    print("测试Redis连接...")
    try:
        my_connection = redis.Redis(
            host=REDIS_HOST, 
            port=REDIS_PORT, 
            password=REDIS_PASSWORD, 
            db=REDIS_DB
        )
        my_connection.ping()
        print("✓ Redis连接成功")
        return True
    except Exception as e:
        print("✗ Redis连接失败:", str(e))
        return False

def test_queue_operations():
    """测试队列操作"""
    print("\n测试队列操作...")
    try:
        # 建立Redis连接
        my_connection = redis.Redis(
            host=REDIS_HOST, 
            port=REDIS_PORT, 
            password=REDIS_PASSWORD, 
            db=REDIS_DB
        )
        q = Queue('test', connection=my_connection)
        
        # 创建一个简单的测试任务
        def simple_test_task():
            return "测试任务执行成功"
        
        # 将任务添加到队列
        job = q.enqueue(simple_test_task)
        print("✓ 任务已添加到队列，Job ID:", job.id)
        
        # 等待任务执行
        time.sleep(2)
        
        # 检查任务状态
        job = Job.fetch(job.id)
        print("✓ 任务状态:", job.get_status())
        print("✓ 任务结果:", job.result)
        
        return True
    except Exception as e:
        print("✗ 队列操作失败:", str(e))
        return False

def test_runcommand_function():
    """测试runcommand函数"""
    print("\n测试runcommand函数...")
    try:
        # 创建一个临时目录
        with tempfile.TemporaryDirectory() as temp_dir:
            # 创建测试文件
            test_file = os.path.join(temp_dir, "test.txt")
            with open(test_file, 'w') as f:
                f.write("Hello, World!")
            
            # 测试命令
            commands = [
                f"echo '当前工作目录: {temp_dir}'",
                f"ls -la {temp_dir}",
                f"cat {test_file}"
            ]
            
            # 执行runcommand函数
            result = tasks.runcommand(temp_dir, commands)
            print("✓ runcommand执行成功")
            print("输出结果:")
            print(result)
            return True
    except Exception as e:
        print("✗ runcommand函数测试失败:", str(e))
        return False

def test_echo_function():
    """测试echo函数"""
    print("\n测试echo函数...")
    try:
        result = tasks.echo("这是一个测试消息")
        print("✓ echo函数执行成功")
        print("返回值:", result)
        return True
    except Exception as e:
        print("✗ echo函数测试失败:", str(e))
        return False

def test_worker_setup():
    """测试worker设置"""
    print("\n测试worker设置...")
    try:
        # 测试worker基本设置
        from rq import Worker
        my_connection = redis.Redis(
            host=REDIS_HOST, 
            port=REDIS_PORT, 
            password=REDIS_PASSWORD, 
            db=REDIS_DB
        )
        
        # 创建队列
        q = Queue('test', connection=my_connection)
        
        # 创建一个worker实例
        w = Worker([q], connection=my_connection)
        print("✓ Worker创建成功")
        print("队列:", w.queue_names)
        return True
    except Exception as e:
        print("✗ Worker设置测试失败:", str(e))
        return False

def main():
    """主测试函数"""
    print("=" * 50)
    print("Redis Queue系统基本功能测试")
    print("=" * 50)
    
    tests = [
        test_redis_connection,
        test_queue_operations,
        test_runcommand_function,
        test_echo_function,
        test_worker_setup
    ]
    
    passed = 0
    total = len(tests)
    
    for test_func in tests:
        if test_func():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"测试完成: {passed}/{total} 通过")
    
    if passed == total:
        print("✓ 所有测试通过！系统基本功能正常。")
    else:
        print("✗ 部分测试失败，请检查系统配置。")
    
    print("=" * 50)

if __name__ == "__main__":
    main()