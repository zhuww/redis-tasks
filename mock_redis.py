#!/usr/bin/env python3
"""
模拟 Redis 服务器
用于在 Windows 环境下测试 Redis 回调功能
"""

import socket
import threading
import time
import json
import os
import signal

class MockRedisServer:
    def __init__(self, host='127.0.0.1', port=6379):
        self.host = host
        self.port = port
        self.server_socket = None
        self.running = False
        self.connections = []
        self.data_stores = {
            1: {},  # DB1: 任务队列
            2: {'task_start': []},  # DB2: 任务开始通知
            3: {'task_result': []},  # DB3: 任务结果日志
        }
    
    def start(self):
        """启动模拟 Redis 服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.running = True
            
            print(f"🚀 Mock Redis 服务器启动在 {self.host}:{self.port}")
            
            # 启动接受连接的线程
            accept_thread = threading.Thread(target=self.accept_connections)
            accept_thread.daemon = True
            accept_thread.start()
            
            return True
        except Exception as e:
            print(f"❌ Mock Redis 服务器启动失败: {e}")
            return False
    
    def accept_connections(self):
        """接受客户端连接"""
        while self.running:
            try:
                client_socket, client_address = self.server_socket.accept()
                print(f"📡 Mock Redis 客户端连接: {client_address}")
                
                # 为每个客户端创建处理线程
                client_thread = threading.Thread(
                    target=self.handle_client,
                    args=(client_socket, client_address)
                )
                client_thread.daemon = True
                client_thread.start()
                
                self.connections.append(client_socket)
            except Exception as e:
                if self.running:
                    print(f"❌ 接受连接时出错: {e}")
                break
    
    def handle_client(self, client_socket, client_address):
        """处理客户端请求"""
        try:
            while self.running:
                # 接收数据
                data = client_socket.recv(4096)
                if not data:
                    break
                
                # 简单解析 Redis 协议
                request = data.decode('utf-8').strip()
                print(f"📥 Mock Redis 收到请求: {request[:100]}...")
                
                # 处理 LPUSH 命令 (用于添加任务开始/结果通知)
                if 'LPUSH' in request.upper():
                    self.handle_lpush(client_socket, request)
                # 处理 PING 命令
                elif 'PING' in request.upper():
                    client_socket.send(b'+PONG\r\n')
                # 处理 SELECT 命令 (选择数据库)
                elif 'SELECT' in request.upper():
                    client_socket.send(b'+OK\r\n')
                # 处理 QUIT 命令
                elif 'QUIT' in request.upper():
                    client_socket.send(b'+OK\r\n')
                    break
                else:
                    # 默认响应
                    client_socket.send(b'+OK\r\n')
                    
        except Exception as e:
            print(f"❌ 处理客户端请求时出错: {e}")
        finally:
            try:
                client_socket.close()
                if client_socket in self.connections:
                    self.connections.remove(client_socket)
                print(f"📡 Mock Redis 客户端断开连接: {client_address}")
            except:
                pass
    
    def handle_lpush(self, client_socket, request):
        """处理 LPUSH 命令"""
        try:
            # 简单解析 LPUSH 命令
            # 格式: LPUSH key value
            parts = request.split()
            if len(parts) >= 3:
                key = parts[1]
                value = ' '.join(parts[2:])
                
                # 尝试解析 JSON 值
                try:
                    json_value = json.loads(value)
                    print(f"📤 Mock Redis 添加到 {key}: {json_value}")
                except json.JSONDecodeError:
                    json_value = value
                    print(f"📤 Mock Redis 添加到 {key}: {value}")
                
                # 存储到适当的数据库
                db2_data = self.data_stores[2]
                db3_data = self.data_stores[3]
                
                if key == 'task_start':
                    db2_data[key].append(json_value)
                    print(f"📋 DB2 {key} 列表现在有 {len(db2_data[key])} 项")
                elif key == 'task_result':
                    db3_data[key].append(json_value)
                    print(f"📋 DB3 {key} 列表现在有 {len(db3_data[key])} 项")
                
                # 发送成功响应
                client_socket.send(b':1\r\n')  # Redis 整数响应
            else:
                client_socket.send(b'-ERR wrong number of arguments\r\n')
        except Exception as e:
            print(f"❌ 处理 LPUSH 命令时出错: {e}")
            client_socket.send(b'-ERR internal error\r\n')
    
    def stop(self):
        """停止模拟 Redis 服务器"""
        self.running = False
        
        # 关闭所有客户端连接
        for connection in self.connections[:]:
            try:
                connection.close()
            except:
                pass
        
        # 关闭服务器套接字
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        
        print("🛑 Mock Redis 服务器已停止")
    
    def get_data(self, db_num, key):
        """获取存储的数据"""
        if db_num in self.data_stores and key in self.data_stores[db_num]:
            return self.data_stores[db_num][key]
        return []
    
    def clear_data(self, db_num):
        """清空指定数据库的数据"""
        if db_num in self.data_stores:
            for key in self.data_stores[db_num]:
                if isinstance(self.data_stores[db_num][key], list):
                    self.data_stores[db_num][key] = []
                else:
                    self.data_stores[db_num][key] = {}

def start_mock_redis_server():
    """启动模拟 Redis 服务器"""
    server = MockRedisServer()
    
    def signal_handler(signum, frame):
        print("\n🛑 收到停止信号，正在关闭 Mock Redis 服务器...")
        server.stop()
        os._exit(0)
    
    # 注册信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    if server.start():
        print("💡 Mock Redis 服务器已启动，按 Ctrl+C 停止")
        try:
            # 保持服务器运行
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 收到键盘中断，正在关闭 Mock Redis 服务器...")
        finally:
            server.stop()
    else:
        print("❌ 无法启动 Mock Redis 服务器")
        return None
    
    return server

if __name__ == "__main__":
    start_mock_redis_server()