#!/bin/bash

cd "$(dirname "$0")"

PYTHON_CMD=""

if command -v python3.12 &> /dev/null; then
    PYTHON_CMD="python3.12"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    echo "错误: 未找到 Python 解释器"
    exit 1
fi

echo "============================================"
echo "  统一启动项管理器"
echo "  使用 $PYTHON_CMD"
echo "============================================"
echo ""

if [ ! -d "venv" ]; then
    echo "正在创建虚拟环境..."
    $PYTHON_CMD -m venv venv
    source venv/bin/activate
    echo "正在安装依赖..."
    pip install --upgrade pip
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

echo ""
echo "启动应用..."
echo "访问 http://127.0.0.1:5000"
echo "按 Ctrl+C 退出"
echo ""

$PYTHON_CMD main.py
