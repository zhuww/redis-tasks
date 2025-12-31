# 路由文件

from flask import Blueprint, render_template, jsonify, request, current_app as app
from app.models import Task, Log, TaskStats
from rq import Queue
from app import redis_conn
import time
import os
import uuid

# 创建蓝图
main_bp = Blueprint('main', __name__)


# 主页面
@main_bp.route('/')
def index():
    """渲染主页面"""
    return render_template('index.html', app_name=app.config['APP_NAME'])


# API: 获取任务列表
@main_bp.route('/api/tasks', methods=['GET'])
def get_tasks():
    """获取任务列表"""
    try:
        # 获取查询参数
        status = request.args.get('status')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', app.config['PER_PAGE']))
        
        # 获取任务列表
        tasks, total = Task.get_all(status=status, page=page, per_page=per_page)
        
        # 转换为字典列表
        tasks_dict = [task.to_dict() for task in tasks]
        
        # 返回JSON响应
        return jsonify({
            'tasks': tasks_dict,
            'total': total,
            'page': page,
            'per_page': per_page
        }), 200
    except Exception as e:
        app.logger.error(f"获取任务列表失败: {e}")
        return jsonify({'error': '获取任务列表失败'}), 500


# API: 提交任务
@main_bp.route('/api/tasks/submit', methods=['POST'])
def submit_tasks():
    """提交任务"""
    try:
        # 获取请求数据
        data = request.get_json()
        if not data or 'files' not in data:
            return jsonify({'error': '请求数据无效'}), 400
        
        files = data['files']
        if not isinstance(files, list):
            return jsonify({'error': '文件列表必须是数组'}), 400
        
        # 初始化任务列表
        tasks = []
        
        # 创建Redis队列
        redis_queue = redis_conn.connection_pool.connection_kwargs.copy()
        redis_queue['db'] = app.config['REDIS_DB_TASK_QUEUE']
        r_queue = redis_conn.__class__(**redis_queue)
        q = Queue('default', connection=r_queue)
        
        # 导入任务函数
        from tasks import process_file
        
        # 处理每个文件
        for file in files:
            file_path = file.get('file_path')
            file_name = file.get('file_name')
            
            if not file_path or not file_name:
                continue
            
            # 生成唯一任务ID
            task_id = f"task_{uuid.uuid4().hex[:8]}_{int(time.time())}"
            
            # 创建任务对象
            task = Task(
                task_id=task_id,
                file_path=file_path,
                file_name=file_name,
                status='pending'
            )
            
            # 保存任务到Redis
            if task.save():
                # 将任务添加到队列
                q.enqueue(process_file, file_path, job_id=task_id, timeout=app.config['TASK_TIMEOUT'])
                tasks.append(task_id)
        
        # 更新任务统计
        TaskStats.update_stats()
        
        # 返回JSON响应
        return jsonify({
            'success': True,
            'tasks': tasks,
            'message': f"{len(tasks)}个任务提交成功"
        }), 200
    except Exception as e:
        app.logger.error(f"提交任务失败: {e}")
        return jsonify({'error': '提交任务失败'}), 500


# API: 重新提交任务
@main_bp.route('/api/tasks/resubmit', methods=['POST'])
def resubmit_tasks():
    """重新提交任务"""
    try:
        # 获取请求数据
        data = request.get_json()
        if not data or 'task_ids' not in data:
            return jsonify({'error': '请求数据无效'}), 400
        
        task_ids = data['task_ids']
        if not isinstance(task_ids, list):
            return jsonify({'error': '任务ID列表必须是数组'}), 400
        
        # 初始化结果列表
        resubmitted_tasks = []
        
        # 创建Redis队列
        redis_queue = redis_conn.connection_pool.connection_kwargs.copy()
        redis_queue['db'] = app.config['REDIS_DB_TASK_QUEUE']
        r_queue = redis_conn.__class__(**redis_queue)
        q = Queue('default', connection=r_queue)
        
        # 导入任务函数
        from tasks import process_file
        
        # 处理每个任务
        for task_id in task_ids:
            # 获取任务
            task = Task.get(task_id)
            if not task:
                continue
            
            # 重新提交任务
            if task.resubmit():
                # 将任务添加到队列
                q.enqueue(process_file, task.file_path, job_id=task_id, timeout=app.config['TASK_TIMEOUT'])
                resubmitted_tasks.append(task_id)
        
        # 更新任务统计
        TaskStats.update_stats()
        
        # 返回JSON响应
        return jsonify({
            'success': True,
            'tasks': resubmitted_tasks,
            'message': f"{len(resubmitted_tasks)}个任务重新提交成功"
        }), 200
    except Exception as e:
        app.logger.error(f"重新提交任务失败: {e}")
        return jsonify({'error': '重新提交任务失败'}), 500


# API: 获取任务详情
@main_bp.route('/api/tasks/<task_id>', methods=['GET'])
def get_task(task_id):
    """获取任务详情"""
    try:
        # 获取任务
        task = Task.get(task_id)
        if not task:
            return jsonify({'error': '任务不存在'}), 404
        
        # 返回JSON响应
        return jsonify(task.to_dict()), 200
    except Exception as e:
        app.logger.error(f"获取任务详情失败: {e}")
        return jsonify({'error': '获取任务详情失败'}), 500


# API: 获取任务日志
@main_bp.route('/api/tasks/<task_id>/logs', methods=['GET'])
def get_task_logs(task_id):
    """获取任务日志"""
    try:
        # 获取查询参数
        limit = int(request.args.get('limit', 100))
        offset = int(request.args.get('offset', 0))
        
        # 获取日志列表
        logs, total = Log.get_by_task(task_id, limit=limit, offset=offset)
        
        # 转换为字典列表
        logs_dict = [log.to_dict() for log in logs]
        
        # 返回JSON响应
        return jsonify({
            'logs': logs_dict,
            'total': total
        }), 200
    except Exception as e:
        app.logger.error(f"获取任务日志失败: {e}")
        return jsonify({'error': '获取任务日志失败'}), 500


# API: 获取任务统计
@main_bp.route('/api/tasks/stats', methods=['GET'])
def get_task_stats():
    """获取任务统计"""
    try:
        # 获取统计数据
        stats = TaskStats.get_stats()
        
        # 返回JSON响应
        return jsonify(stats), 200
    except Exception as e:
        app.logger.error(f"获取任务统计失败: {e}")
        return jsonify({'error': '获取任务统计失败'}), 500


# API: 自动选择失败任务
@main_bp.route('/api/tasks/failed', methods=['GET'])
def get_failed_tasks():
    """获取所有失败任务"""
    try:
        # 获取所有失败任务
        tasks, _ = Task.get_all(status='failed', page=1, per_page=1000)
        
        # 提取任务ID
        task_ids = [task.task_id for task in tasks]
        
        # 返回JSON响应
        return jsonify({
            'success': True,
            'task_ids': task_ids,
            'message': f"找到{len(task_ids)}个失败任务"
        }), 200
    except Exception as e:
        app.logger.error(f"获取失败任务失败: {e}")
        return jsonify({'error': '获取失败任务失败'}), 500


# API: 删除任务
@main_bp.route('/api/tasks/<task_id>', methods=['DELETE'])
def delete_task(task_id):
    """删除任务"""
    try:
        # 获取任务
        task = Task.get(task_id)
        if not task:
            return jsonify({'error': '任务不存在'}), 404
        
        # 删除任务
        if task.delete():
            # 更新任务统计
            TaskStats.update_stats()
            return jsonify({'success': True, 'message': '任务删除成功'}), 200
        else:
            return jsonify({'error': '任务删除失败'}), 500
    except Exception as e:
        app.logger.error(f"删除任务失败: {e}")
        return jsonify({'error': '删除任务失败'}), 500


# API: 获取应用信息
@main_bp.route('/api/info', methods=['GET'])
def get_app_info():
    """获取应用信息"""
    try:
        # 返回应用信息
        return jsonify({
            'app_name': app.config['APP_NAME'],
            'app_version': app.config['APP_VERSION'],
            'debug': app.config['DEBUG']
        }), 200
    except Exception as e:
        app.logger.error(f"获取应用信息失败: {e}")
        return jsonify({'error': '获取应用信息失败'}), 500
