import sys
import os
import subprocess
import traceback

if __name__ == "__main__":
    try:
        from cleaner.server import main
        main()
    except Exception as error:
        if sys.stderr:
            traceback.print_exc()
        elif os.name == 'nt':
            import ctypes
            detail = traceback.format_exc().strip()
            message = f"{error}\n\n{detail[-900:]}" if detail and str(error) not in detail else (detail[-1000:] or str(error))
            ctypes.windll.user32.MessageBoxW(None, message, "AI 会话清理器启动失败", 0x10)
        elif sys.platform == 'darwin':
            subprocess.run(['/usr/bin/osascript', '-e',
                            'on run argv\n display alert "AI 会话清理器启动失败" message (item 1 of argv) as critical\nend run',
                            str(error)], timeout=120)
        sys.exit(1)
