#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask应用启动脚本
"""

from app import app

if __name__ == '__main__':
    # 启动Flask应用
    app.run(debug=True, host='0.0.0.0', port=5000)
