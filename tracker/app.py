"""
LeetCode 看板的桌面窗口: 起 dashboard/server.py, 开一个独立窗口(pywebview, Windows 上是 Edge WebView2)显示它。

    python app.py                      # 直接跑
    # 打成 tracker/LeetCode看板.exe(gitignore 了; 中间产物丢到临时目录):
    python -m PyInstaller --noconfirm --onefile --windowed --name LeetCode看板 --icon %CD%/app.ico --distpath . --workpath %TEMP%/lc-pyi --specpath %TEMP%/lc-pyi app.py

exe 只是个启动器: 跑的还是仓库里的 dashboard/server.py(用系统的 python), 所以改看板代码 / 加题 / git pull
都不用重新打包, 只有改了这个文件才要重打。

- 8765 上已经有 server 在跑(比如终端里开着): 直接开窗口, 关窗口时不碰它
- 没有: 后台起一个(不弹黑框, 输出写 dashboard/server.log), 关窗口时一起停掉
- 窗口用固定的 WebView2 配置目录(%LOCALAPPDATA%/leetcode-board), localStorage(折叠状态、复习推迟等)关了还在
"""
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import webview

PORT = 8765
URL = f"http://localhost:{PORT}/"
TITLE = "LeetCode 看板"


def find_tracker() -> Path:
    """exe 或 app.py 所在目录往上找, 第一个有 dashboard/server.py 的就是 tracker/。"""
    start = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
    for d in (start, *start.parents):
        if (d / "dashboard" / "server.py").is_file():
            return d
    raise SystemExit(f"找不到 dashboard/server.py(从 {start} 往上找的)—— exe 要放在 tracker/ 里面")


def find_python() -> str:
    if not getattr(sys, "frozen", False):
        return sys.executable                    # python app.py: 就用当前这个解释器
    for name in ("python", "python3", "py"):
        p = shutil.which(name)
        if p and "WindowsApps" not in p:         # 跳过微软商店那个只会弹安装提示的假 python
            return p
    raise SystemExit("PATH 里找不到 python")


def alive() -> bool:
    try:
        with urllib.request.urlopen(URL, timeout=1) as r:
            return r.status == 200
    except OSError:
        return False


def start_server(tracker: Path) -> subprocess.Popen:
    log = open(tracker / "dashboard" / "server.log", "w", encoding="utf-8")
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
    return subprocess.Popen(
        [find_python(), "dashboard/server.py"], cwd=tracker, env=env,
        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def error_page(msg: str) -> str:
    return f"""<!doctype html><meta charset="utf-8">
<body style="font:15px/1.7 system-ui,sans-serif;max-width:620px;margin:12vh auto;padding:0 20px">
<h2>看板 server 没起来</h2><p>{msg}</p></body>"""


def main():
    tracker = find_tracker()
    proc = None
    html = None
    if not alive():
        proc = start_server(tracker)
        deadline = time.time() + 30              # 启动时要先从 meta.json 重建索引
        while not alive():
            if proc.poll() is not None or time.time() > deadline:
                html = error_page(f"看 <code>{tracker / 'dashboard' / 'server.log'}</code> 里的报错。")
                break
            time.sleep(0.2)

    if html:
        webview.create_window(TITLE, html=html, width=720, height=420)
    else:
        webview.create_window(TITLE, URL, width=1440, height=920, min_size=(900, 600))
    storage = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "leetcode-board"
    try:
        webview.start(private_mode=False, storage_path=str(storage))
    finally:
        if proc and proc.poll() is None:         # 只停自己起的那个
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
