import sys
import os
import traceback

LOG = r"e:\xmpy\模具冲压设计辅助工具\.trae\documents\main_wrapper.log"

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
        f.flush()
    print(msg, flush=True)

# 清空日志
with open(LOG, "w", encoding="utf-8") as f:
    pass

log("=" * 60)
log("main.py 包装器启动")
log("Python: " + sys.version)
log("CWD: " + os.getcwd())
log("ARGV: " + str(sys.argv))
log("=" * 60)

try:
    log("1. 设置 sys.path...")
    sys.path.insert(0, r"e:\xmpy\模具冲压设计辅助工具")
    os.chdir(r"e:\xmpy\模具冲压设计辅助工具")
    log("   OK")
    
    log("2. 导入 create_app...")
    from webapp import create_app
    log("   OK")
    
    log("3. 导入 start_desktop...")
    from webapp.desktop import start_desktop
    log("   OK")
    
    log("4. 创建 Flask app...")
    app = create_app()
    log("   OK - routes: " + str(len(list(app.url_map.iter_rules()))))
    
    log("5. 启动 start_desktop...")
    log("   （这将启动 Flask + PyWebView，阻塞直到窗口关闭）")
    ret = start_desktop(app)
    log("6. start_desktop 返回: " + str(ret))
    
except SystemExit as e:
    log("SystemExit: " + str(e))
except Exception as e:
    log("异常: " + str(e))
    log(traceback.format_exc())
finally:
    log("=" * 60)
    log("包装器结束")
    log("=" * 60)