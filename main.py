#!/usr/bin/env python3
import os
import sys
import webbrowser
import time
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.app import app


def open_browser():
    time.sleep(1.5)
    webbrowser.open('http://127.0.0.1:5000')


def main():
    print("=" * 60)
    print("  统一启动项管理器 - macOS Startup Manager")
    print("=" * 60)
    print()
    print("  正在启动服务器...")
    print("  访问地址: http://127.0.0.1:5000")
    print()
    print("  功能:")
    print("    • 扫描 LaunchAgents/LaunchDaemons")
    print("    • 扫描 登录项 (Login Items)")
    print("    • 扫描 Helper Tool")
    print("    • 验证代码签名状态")
    print("    • 监控 CPU/内存占用")
    print("    • 一键禁用/启用启动项")
    print("    • 显示禁用影响说明")
    print()
    print("  按 Ctrl+C 停止服务器")
    print("=" * 60)
    print()
    
    threading.Thread(target=open_browser, daemon=True).start()
    
    try:
        app.run(host='127.0.0.1', port=5000, debug=False)
    except KeyboardInterrupt:
        print("\n\n服务器已停止。")
        sys.exit(0)


if __name__ == '__main__':
    main()
