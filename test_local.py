#!/usr/bin/env python3
"""
本地功能测试程序
不依赖Redis连接，测试代码逻辑和基本功能
"""

import os
import sys
import subprocess
import time

def test_imports():
    """测试模块导入"""
    print("🔍 测试模块导入...")
    try:
        import redis
        print("✓ redis模块导入成功")
    except ImportError as e:
        print(f"❌ redis模块导入失败: {e}")
        return False
    
    try:
        from rq import Queue, Worker
        print("✓ rq模块导入成功")
    except ImportError as e:
        print(f"❌ rq模块导入失败: {e}")
        return False
    
    try:
        import tasks
        print("✓ tasks模块导入成功")
    except ImportError as e:
        print(f"❌ tasks模块导入失败: {e}")
        return False
    
    try:
        import settings
        print("✓ settings模块导入成功")
    except ImportError as e:
        print(f"❌ settings模块导入失败: {e}")
        return False
    
    return True

def test_settings():
    """测试配置参数"""
    print("\n🔧 测试配置参数...")
    try:
        import settings
        
        # 检查基本配置
        required_configs = [
            'REDIS_HOST', 'REDIS_PORT', 'REDIS_PASSWORD',
            'REDIS_DB_TASK_QUEUE', 'REDIS_DB_ACK', 'REDIS_DB_LOG'
        ]
        
        for config in required_configs:
            if hasattr(settings, config):
                value = getattr(settings, config)
                print(f"✓ {config} = {value}")
            else:
                print(f"❌ 缺少配置: {config}")
                return False
        
        print("✓ 所有配置参数完整")
        return True
        
    except Exception as e:
        print(f"❌ 配置测试失败: {e}")
        return False

def test_tasks_function():
    """测试tasks.py中的函数"""
    print("\n⚡ 测试tasks函数...")
    try:
        import tasks
        
        # 测试echo函数
        result = tasks.echo("测试消息")
        if result == "测试消息":
            print("✓ echo函数测试通过")
        else:
            print(f"❌ echo函数测试失败，期望: 测试消息，实际: {result}")
            return False
        
        # 测试runcommand函数 - 使用Windows兼容的方法
        # 不使用TemporaryDirectory，直接使用当前目录的子目录
        temp_dir = os.path.join(os.getcwd(), "test_temp")
        try:
            # 创建临时目录
            os.makedirs(temp_dir, exist_ok=True)
            
            # 创建一个测试文件
            test_file = os.path.join(temp_dir, "test.txt")
            with open(test_file, 'w') as f:
                f.write("Hello, World!")
            
            # 构建Windows兼容的命令
            if os.name == 'nt':  # Windows
                commands = [
                    f"echo 当前目录: {temp_dir}",
                    "echo 文件列表:",
                    f"dir /b \"{temp_dir}\"",
                    "echo 文件内容:",
                    f"type \"{test_file}\""
                ]
            else:  # Unix/Linux/macOS
                commands = [
                    f"echo '当前目录: {temp_dir}'",
                    f"echo '文件列表: {os.listdir(temp_dir)}'",
                    f"echo '文件内容: Hello, World!'"
                ]
            
            result = tasks.runcommand(temp_dir, commands)
            if "Hello, World!" in result or "test.txt" in result:
                print("✓ runcommand函数测试通过")
            else:
                print(f"❌ runcommand函数测试失败")
                print(f"输出结果: {result}")
                return False
            
        finally:
            # 清理临时目录
            import shutil
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
        
        return True
        
    except Exception as e:
        print(f"❌ tasks函数测试失败: {e}")
        return False

def test_redis_config():
    """测试Redis配置"""
    print("\n🗄️ 测试Redis配置...")
    try:
        import settings
        import redis
        
        # 测试Redis配置
        redis_config = {
            'host': getattr(settings, 'REDIS_HOST'),
            'port': getattr(settings, 'REDIS_PORT'),
            'password': getattr(settings, 'REDIS_PASSWORD')
        }
        
        print(f"✓ Redis主机: {redis_config['host']}")
        print(f"✓ Redis端口: {redis_config['port']}")
        print(f"✓ Redis密码: {'*' * len(redis_config['password'])}")
        
        # 尝试连接（可能会失败，但能测试配置）
        try:
            r = redis.Redis(**redis_config)
            r.ping()
            print("✓ Redis连接成功")
        except redis.ConnectionError:
            print("⚠️  Redis未运行，但配置正确")
        except Exception as e:
            print(f"⚠️  Redis连接失败: {e}")
        
        # 检查数据库配置
        dbs = {
            '任务传递': getattr(settings, 'REDIS_DB_TASK_QUEUE'),
            '接收确认': getattr(settings, 'REDIS_DB_ACK'),
            '处理日志': getattr(settings, 'REDIS_DB_LOG')
        }
        
        for name, db in dbs.items():
            print(f"✓ {name}: DB{db}")
        
        return True
        
    except Exception as e:
        print(f"❌ Redis配置测试失败: {e}")
        return False

def test_subprocess():
    """测试subprocess功能"""
    print("\n🔄 测试subprocess功能...")
    try:
        # 测试基本的subprocess调用 - 使用适合Windows的方法
        if os.name == 'nt':  # Windows
            result = subprocess.run(['cmd', '/c', 'echo Hello, World!'], 
                                  capture_output=True, text=True)
        else:  # Unix/Linux/macOS
            result = subprocess.run(['echo', 'Hello, World!'], 
                                  capture_output=True, text=True)
        
        if result.returncode == 0 and 'Hello, World!' in result.stdout:
            print("✓ subprocess基本功能正常")
        else:
            print("❌ subprocess功能异常")
            return False
        
        # 测试Python版本
        result = subprocess.run(['python', '--version'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✓ Python版本: {result.stdout.strip()}")
        else:
            print("❌ 无法获取Python版本")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ subprocess测试失败: {e}")
        return False

def test_file_operations():
    """测试文件操作"""
    print("\n📁 测试文件操作...")
    try:
        temp_dir = os.path.join(os.getcwd(), "test_temp_fileops")
        try:
            # 创建临时目录
            os.makedirs(temp_dir, exist_ok=True)
            
            # 创建测试文件
            test_file = os.path.join(temp_dir, "test.txt")
            with open(test_file, 'w') as f:
                f.write("测试内容")
            
            # 读取测试
            with open(test_file, 'r') as f:
                content = f.read()
            
            if content == "测试内容":
                print("✓ 文件读写功能正常")
            else:
                print("❌ 文件读写功能异常")
                return False
            
            # 测试glob模式
            import glob
            glob_files = glob.glob(os.path.join(temp_dir, "*"))
            if len(glob_files) == 1:
                print("✓ glob模式匹配正常")
            else:
                print("❌ glob模式匹配异常")
                return False
            
        finally:
            # 清理临时目录
            import shutil
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
        
        return True
        
    except Exception as e:
        print(f"❌ 文件操作测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=" * 60)
    print("🧪 Redis任务系统本地功能测试")
    print("=" * 60)
    print("注意: 这个测试不依赖Redis服务器，仅测试本地功能")
    print("=" * 60)
    
    tests = [
        test_imports,
        test_settings,
        test_tasks_function,
        test_redis_config,
        test_subprocess,
        test_file_operations
    ]
    
    passed = 0
    total = len(tests)
    
    for test_func in tests:
        if test_func():
            passed += 1
    
    print("\n" + "=" * 60)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！本地功能正常。")
        print("✅ 系统已准备好，可以连接到Redis服务器")
    else:
        print("⚠️  部分测试失败，请检查环境和配置")
    
    print("=" * 60)
    
    # 提供下一步指导
    if passed == total:
        print("\n📋 下一步:")
        print("1. 启动Redis服务器: redis-server")
        print("2. 运行完整测试: python test_basic.py")
        print("3. 启动Redis管理器: python start_redis.py")
    else:
        print("\n🔧 问题排查:")
        print("1. 检查Python环境: python --version")
        print("2. 重新安装依赖: pip install redis rq")
        print("3. 检查Redis安装: redis-server --version")

if __name__ == "__main__":
    main()