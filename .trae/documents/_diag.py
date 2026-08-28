import sys
import os

# 写入文件日志
log_path = r"e:\xmpy\模具冲压设计辅助工具\.trae\documents\pywebview_diag.log"
with open(log_path, "w", encoding="utf-8") as f:
    f.write("1. 开始诊断\n")
    f.flush()

    try:
        import webview
        f.write("2. pywebview 导入成功\n")
        f.flush()
    except Exception as e:
        f.write(f"2. pywebview 导入失败: {e}\n")
        f.flush()
        sys.exit(1)

    try:
        f.write("3. 创建窗口...\n")
        f.flush()
        window = webview.create_window("测试", html="<h1>Hello PyWebView</h1>", width=600, height=400)
        f.write("4. 窗口创建成功\n")
        f.flush()
    except Exception as e:
        f.write(f"4. 窗口创建失败: {e}\n")
        f.flush()
        sys.exit(2)

    try:
        f.write("5. 启动 PyWebView...\n")
        f.flush()
        webview.start(debug=False)
        f.write("6. PyWebView 正常退出\n")
        f.flush()
    except Exception as e:
        f.write(f"5. PyWebView 启动失败: {e}\n")
        f.flush()
        import traceback
        f.write(traceback.format_exc())
        f.flush()
        sys.exit(3)

    f.write("7. 诊断完成\n")
    f.flush()

print("诊断完成，查看日志:", log_path)