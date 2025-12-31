// 应用程序主文件

// 全局变量
let currentPage = 1;
let totalPages = 1;
let selectedFiles = [];
let selectedTasks = [];
let taskStats = {
    pending: 0,
    running: 0,
    success: 0,
    failed: 0
};

// DOM加载完成后执行
$(document).ready(function() {
    // 初始化应用
    initApp();
    
    // 绑定事件
    bindEvents();
    
    // 加载任务列表
    loadTasks();
    
    // 加载任务统计
    loadStats();
    
    // 定期刷新任务列表和统计数据
    setInterval(loadTasks, 5000);  // 每5秒刷新一次任务列表
    setInterval(loadStats, 3000);  // 每3秒刷新一次统计数据
});


// 初始化应用
function initApp() {
    console.log('应用初始化完成');
}


// 绑定事件
function bindEvents() {
    // 文件选择事件
    $('#file-input').on('change', handleFileSelect);
    
    // 表单提交事件
    $('#upload-form').on('submit', handleFormSubmit);
    
    // 全选按钮事件
    $('#select-all-btn').on('click', selectAllTasks);
    
    // 选择失败任务按钮事件
    $('#select-failed-btn').on('click', selectFailedTasks);
    
    // 清空选择按钮事件
    $('#clear-selection-btn').on('click', clearSelection);
    
    // 重新提交按钮事件
    $('#resubmit-btn').on('click', resubmitSelectedTasks);
    
    // 删除按钮事件
    $('#delete-btn').on('click', deleteSelectedTasks);
    
    // 表格全选复选框事件
    $('#select-all-checkbox').on('change', toggleAllTasks);
    
    // 分页点击事件
    $(document).on('click', '.page-link', handlePagination);
}


// 处理文件选择
function handleFileSelect(e) {
    const files = e.target.files;
    selectedFiles = [];
    
    // 清空已选择文件列表
    $('#selected-files').empty();
    
    // 处理每个选中的文件
    for (let i = 0; i < files.length; i++) {
        const file = files[i];
        
        // 验证文件类型
        if (file.name.endsWith('.fil')) {
            selectedFiles.push(file);
            
            // 添加到已选择文件列表
            const listItem = $('<li>')
                .addClass('list-group-item d-flex justify-content-between align-items-center file-item')
                .attr('data-index', i)
                .html(`
                    <span><i class="fas fa-file-alt me-2"></i>${file.name}</span>
                    <button type="button" class="btn btn-sm btn-danger remove-file" data-index="${i}">
                        <i class="fas fa-times"></i>
                    </button>
                `);
            
            $('#selected-files').append(listItem);
        }
    }
    
    // 绑定移除文件按钮事件
    $('.remove-file').on('click', removeFile);
}


// 移除文件
function removeFile(e) {
    const index = $(e.target).closest('.remove-file').data('index');
    selectedFiles.splice(index, 1);
    $(`#selected-files li[data-index="${index}"]`).remove();
    
    // 更新剩余文件的索引
    $('#selected-files li').each(function(i) {
        $(this).attr('data-index', i);
        $(this).find('.remove-file').attr('data-index', i);
    });
}


// 处理表单提交
function handleFormSubmit(e) {
    e.preventDefault();
    
    if (selectedFiles.length === 0) {
        alert('请选择要提交的文件');
        return;
    }
    
    // 禁用提交按钮
    $('#submit-btn').prop('disabled', true).text('提交中...');
    
    // 准备提交数据
    const filesData = selectedFiles.map(file => ({
        file_path: file.name,  // 在实际应用中，这里应该是服务器上的文件路径
        file_name: file.name
    }));
    
    // 发送请求
    $.ajax({
        url: '/api/tasks/submit',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ files: filesData }),
        success: function(response) {
            alert(`${response.message}`);
            
            // 清空已选择文件
            selectedFiles = [];
            $('#selected-files').empty();
            $('#file-input').val('');
            
            // 刷新任务列表
            loadTasks();
        },
        error: function(xhr, status, error) {
            alert('提交任务失败：' + (xhr.responseJSON?.error || '未知错误'));
        },
        complete: function() {
            // 启用提交按钮
            $('#submit-btn').prop('disabled', false).text('提交任务');
        }
    });
}


// 加载任务列表
function loadTasks() {
    $.ajax({
        url: `/api/tasks?page=${currentPage}`,
        type: 'GET',
        success: function(response) {
            renderTasks(response.tasks);
            renderPagination(response.total, response.per_page);
        },
        error: function(xhr, status, error) {
            console.error('加载任务列表失败：', error);
        }
    });
}


// 渲染任务列表
function renderTasks(tasks) {
    const tbody = $('#tasks-tbody');
    tbody.empty();
    
    if (tasks.length === 0) {
        tbody.append(`
            <tr>
                <td colspan="8" class="text-center py-4 text-muted">
                    <i class="fas fa-inbox me-2"></i>暂无任务
                </td>
            </tr>
        `);
        return;
    }
    
    tasks.forEach(task => {
        const row = $('<tr>').addClass('task-row');
        
        // 格式化时间
        const submitTime = task.submit_time ? formatDateTime(task.submit_time) : '-';
        const startTime = task.start_time ? formatDateTime(task.start_time) : '-';
        const endTime = task.end_time ? formatDateTime(task.end_time) : '-';
        
        // 渲染任务行
        row.html(`
            <td>
                <input type="checkbox" class="form-check-input task-checkbox" value="${task.task_id}">
            </td>
            <td>
                <a href="#" class="task-name" data-task-id="${task.task_id}">
                    ${task.file_name}
                </a>
            </td>
            <td>
                <span class="task-status ${task.status}">${getStatusText(task.status)}</span>
            </td>
            <td>${submitTime}</td>
            <td>${startTime}</td>
            <td>${endTime}</td>
            <td>${task.retries}</td>
            <td>
                <button type="button" class="btn btn-sm btn-info view-details" data-task-id="${task.task_id}" data-bs-toggle="modal" data-bs-target="#task-details-modal">
                    <i class="fas fa-eye"></i>
                </button>
            </td>
        `);
        
        tbody.append(row);
    });
    
    // 绑定任务名称点击事件
    $('.task-name').on('click', viewTaskDetails);
    
    // 绑定查看详情按钮事件
    $('.view-details').on('click', viewTaskDetails);
    
    // 绑定任务复选框事件
    $('.task-checkbox').on('change', handleTaskCheckboxChange);
}


// 渲染分页
function renderPagination(total, perPage) {
    totalPages = Math.ceil(total / perPage);
    const pagination = $('#pagination');
    pagination.empty();
    
    if (totalPages <= 1) {
        return;
    }
    
    // 上一页
    const prevClass = currentPage === 1 ? 'disabled' : '';
    pagination.append(`
        <li class="page-item ${prevClass}">
            <a class="page-link" href="#" data-page="${currentPage - 1}">
                <i class="fas fa-chevron-left"></i>
            </a>
        </li>
    `);
    
    // 页码
    for (let i = 1; i <= totalPages; i++) {
        const activeClass = currentPage === i ? 'active' : '';
        pagination.append(`
            <li class="page-item ${activeClass}">
                <a class="page-link" href="#" data-page="${i}">${i}</a>
            </li>
        `);
    }
    
    // 下一页
    const nextClass = currentPage === totalPages ? 'disabled' : '';
    pagination.append(`
        <li class="page-item ${nextClass}">
            <a class="page-link" href="#" data-page="${currentPage + 1}">
                <i class="fas fa-chevron-right"></i>
            </a>
        </li>
    `);
}


// 处理分页点击
function handlePagination(e) {
    e.preventDefault();
    
    const page = parseInt($(e.target).closest('.page-link').data('page'));
    if (page >= 1 && page <= totalPages && page !== currentPage) {
        currentPage = page;
        loadTasks();
    }
}


// 加载任务统计
function loadStats() {
    $.ajax({
        url: '/api/tasks/stats',
        type: 'GET',
        success: function(response) {
            updateStats(response);
        },
        error: function(xhr, status, error) {
            console.error('加载任务统计失败：', error);
        }
    });
}


// 更新任务统计
function updateStats(stats) {
    taskStats = stats;
    
    // 更新统计数字
    $('#pending-count').text(stats.pending);
    $('#running-count').text(stats.running);
    $('#success-count').text(stats.success);
    $('#failed-count').text(stats.failed);
}


// 选择所有任务
function selectAllTasks() {
    $('.task-checkbox').prop('checked', true);
    updateSelectedTasks();
}


// 选择失败任务
function selectFailedTasks() {
    // 先清空当前选择
    clearSelection();
    
    // 调用API获取失败任务
    $.ajax({
        url: '/api/tasks/failed',
        type: 'GET',
        success: function(response) {
            response.task_ids.forEach(taskId => {
                $(`.task-checkbox[value="${taskId}"]`).prop('checked', true);
            });
            updateSelectedTasks();
        },
        error: function(xhr, status, error) {
            console.error('获取失败任务失败：', error);
        }
    });
}


// 清空选择
function clearSelection() {
    $('.task-checkbox').prop('checked', false);
    updateSelectedTasks();
}


// 处理任务复选框变化
function handleTaskCheckboxChange() {
    updateSelectedTasks();
}


// 更新选中的任务列表
function updateSelectedTasks() {
    selectedTasks = $('.task-checkbox:checked').map(function() {
        return $(this).val();
    }).get();
    
    console.log('选中的任务：', selectedTasks);
}


// 切换所有任务的选择状态
function toggleAllTasks(e) {
    const isChecked = e.target.checked;
    $('.task-checkbox').prop('checked', isChecked);
    updateSelectedTasks();
}


// 重新提交选中的任务
function resubmitSelectedTasks() {
    if (selectedTasks.length === 0) {
        alert('请选择要重新提交的任务');
        return;
    }
    
    if (!confirm(`确定要重新提交选中的 ${selectedTasks.length} 个任务吗？`)) {
        return;
    }
    
    // 发送请求
    $.ajax({
        url: '/api/tasks/resubmit',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ task_ids: selectedTasks }),
        success: function(response) {
            alert(`${response.message}`);
            
            // 清空选择
            clearSelection();
            
            // 刷新任务列表
            loadTasks();
        },
        error: function(xhr, status, error) {
            alert('重新提交任务失败：' + (xhr.responseJSON?.error || '未知错误'));
        }
    });
}


// 删除选中的任务
function deleteSelectedTasks() {
    if (selectedTasks.length === 0) {
        alert('请选择要删除的任务');
        return;
    }
    
    if (!confirm(`确定要删除选中的 ${selectedTasks.length} 个任务吗？此操作不可恢复。`)) {
        return;
    }
    
    // 逐个删除任务
    let deletedCount = 0;
    let errors = 0;
    
    selectedTasks.forEach(taskId => {
        $.ajax({
            url: `/api/tasks/${taskId}`,
            type: 'DELETE',
            success: function() {
                deletedCount++;
            },
            error: function() {
                errors++;
            },
            complete: function() {
                // 所有请求完成后
                if (deletedCount + errors === selectedTasks.length) {
                    alert(`成功删除 ${deletedCount} 个任务，失败 ${errors} 个任务`);
                    
                    // 清空选择
                    clearSelection();
                    
                    // 刷新任务列表
                    loadTasks();
                }
            }
        });
    });
}


// 查看任务详情
function viewTaskDetails(e) {
    e.preventDefault();
    
    const taskId = $(e.target).closest('[data-task-id]').data('task-id');
    
    // 加载任务详情
    $.ajax({
        url: `/api/tasks/${taskId}`,
        type: 'GET',
        success: function(task) {
            renderTaskDetails(task);
            
            // 加载任务日志
            loadTaskLogs(taskId);
        },
        error: function(xhr, status, error) {
            console.error('加载任务详情失败：', error);
        }
    });
}


// 渲染任务详情
function renderTaskDetails(task) {
    const content = $('#task-details-content');
    content.empty();
    
    // 格式化时间
    const submitTime = task.submit_time ? formatDateTime(task.submit_time) : '-';
    const startTime = task.start_time ? formatDateTime(task.start_time) : '-';
    const endTime = task.end_time ? formatDateTime(task.end_time) : '-';
    
    // 渲染详情
    content.html(`
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">任务ID</div>
            <div class="col-md-9 task-detail-value">${task.task_id}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">文件名</div>
            <div class="col-md-9 task-detail-value">${task.file_name}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">文件路径</div>
            <div class="col-md-9 task-detail-value">${task.file_path}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">状态</div>
            <div class="col-md-9 task-detail-value">
                <span class="task-status ${task.status}">${getStatusText(task.status)}</span>
            </div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">提交时间</div>
            <div class="col-md-9 task-detail-value">${submitTime}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">开始时间</div>
            <div class="col-md-9 task-detail-value">${startTime}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">结束时间</div>
            <div class="col-md-9 task-detail-value">${endTime}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">客户端ID</div>
            <div class="col-md-9 task-detail-value">${task.client_id || '-'}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">重试次数</div>
            <div class="col-md-9 task-detail-value">${task.retries}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">优先级</div>
            <div class="col-md-9 task-detail-value">${task.priority}</div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">错误信息</div>
            <div class="col-md-9 task-detail-value">
                ${task.error_message ? `<pre>${task.error_message}</pre>` : '-'}
            </div>
        </div>
        <div class="row task-detail-row">
            <div class="col-md-3 task-detail-label">执行日志</div>
            <div class="col-md-9 task-detail-value">
                <div id="task-logs" class="log-container">
                    <div class="text-center text-muted">加载日志中...</div>
                </div>
            </div>
        </div>
    `);
}


// 加载任务日志
function loadTaskLogs(taskId) {
    $.ajax({
        url: `/api/tasks/${taskId}/logs`,
        type: 'GET',
        success: function(response) {
            renderTaskLogs(response.logs);
        },
        error: function(xhr, status, error) {
            console.error('加载任务日志失败：', error);
            $('#task-logs').html('<div class="text-center text-danger">加载日志失败</div>');
        }
    });
}


// 渲染任务日志
function renderTaskLogs(logs) {
    const container = $('#task-logs');
    container.empty();
    
    if (logs.length === 0) {
        container.html('<div class="text-center text-muted">暂无日志</div>');
        return;
    }
    
    logs.forEach(log => {
        const logEntry = $('<div>').addClass('log-entry');
        
        // 格式化时间
        const logTime = formatDateTime(log.timestamp);
        
        // 渲染日志条目
        logEntry.html(`
            <div class="log-time">${logTime}</div>
            <div class="log-message log-level-${log.level}">${log.message}</div>
        `);
        
        container.append(logEntry);
    });
}


// 辅助函数：格式化日期时间
function formatDateTime(timestamp) {
    const date = new Date(timestamp * 1000);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
}


// 辅助函数：获取状态文本
function getStatusText(status) {
    const statusMap = {
        'pending': '待处理',
        'running': '处理中',
        'success': '成功',
        'failed': '失败'
    };
    return statusMap[status] || status;
}
