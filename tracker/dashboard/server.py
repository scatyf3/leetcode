#!/usr/bin/env python3
"""
LeetCode dashboard — 数据结构 x 算法范式 看板.

后端纯标准库(http.server + sqlite3),零 pip 安装. 前端是 dashboard/web/ 下的 Vite 工程,
这里只伺候它的构建产物 dashboard/web/dist/ (先在 tracker/ 目录下 npm install && npm run build).

真相源 : 每个题目文件夹里的 meta.json (git 可追踪)
索引层 : data.db  (SQLite, 由 /api/sync 从 meta.json 重建, gitignore)
笔记   : 题目文件夹里的 note.md / explain.md ... 直接读写磁盘

第二个视图「坐标系」(覆盖 x 深度) 的分层和时间线在 dashboard/plan.json (手改, git 追踪).
掌握度不另存: S1/S2/S3 全部由 meta.json 的 familiarity (L0..L4, 含半档 L1.5 / L2.5 / L3.5) 算出来.
一个字段一条阶梯, 不会出现 "L2 但标了 S1" 这种自相矛盾的状态.

run:
    python dashboard/server.py
then open http://localhost:8765
"""
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from datetime import date, timedelta
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, unquote, parse_qs

import fsrs              # FSRS-6 调度算法(见 dashboard/fsrs.py)
import scaffold          # 题号/题名 -> 建题目文件夹(见 dashboard/scaffold.py)
import syntax            # 第二个牌组: 语法卡(见 dashboard/syntax.py)
import card_comments     # 复习时给 agent 留的卡片批注(见 dashboard/card_comments.py)
import save_chat        # Claude Code 会话 -> 题目文件夹的 chat.md(见 dashboard/save_chat.py)
import inbox             # 手机上(只读站 + GitHub token)的复习记录, 经 data 分支落回来(见 dashboard/inbox.py)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent                 # tracker/: 题目文件夹 + 看板
BLOG = REPO.parent / "blog" / "docs"   # 结构 / 范式文档归 blog 那边的 VitePress 站, 看板只读
DB = HERE / "data.db"
STRUCT_DIR = BLOG / "structures"   # per-data-structure trick docs (markdown)
PLAN = HERE / "plan.json"          # coverage x depth curriculum (hand-edited)
PARADIGM_DIR = BLOG / "paradigms"  # per-paradigm trick docs (双指针 / 贪心 / dp ...)
NOTES_DIR = REPO / "notes"         # cross-cutting notes, not tied to one problem
SCRATCH = "scratch.md"             # 随想收件箱: 速记先落这里, 想清楚了再挪走
PORT = 8765
REVIEW_LOG = HERE / "reviews.jsonl"   # 每次评分追加一行, git 追踪, 留给以后跑 FSRS 优化器
EDIT_LOG = HERE / "edits.jsonl"       # 每次改标签/难度/状态追加一行, git 追踪, 留给以后画"标签什么时候长出来的"
ATTEMPT_LOG = HERE / "attempts.jsonl"  # 每次「做了一遍」打卡追加一行, git 追踪, 日课/配速的复习那半边靠它
MOCK_LOG = HERE / "mock.jsonl"         # 随机抽题模拟面试, 一轮一行(抽题时追加, 记结果时整份重写), git 追踪
EXPLAIN_LOG = HERE / "explain.jsonl"   # 讲题: 每天一行(抽的两道 + 讲清楚没), 记结果时整份重写, git 追踪
SESSION_FILE = HERE / "session.json"  # 当前这轮复习的队列快照, **易失状态**, 不进 git
_REVIEW_LOCK = threading.Lock()       # ThreadingHTTPServer + meta.json 读改写 + 日志追加, 必须串行
# 前端是 Vite 构建的(源码 dashboard/web/, 见 README「前端」), 这里只伺候产物。
# 产物 gitignore 了: 新 clone 下来要先在 tracker/ 目录下 `npm install && npm run build` 一次。
WEB_DIST = HERE / "web" / "dist"
STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
}
NO_BUILD_PAGE = """<!doctype html><meta charset="utf-8"><title>LeetCode 看板 · 还没构建</title>
<body style="font:15px/1.7 system-ui,sans-serif;max-width:620px;margin:12vh auto;padding:0 20px">
<h2>前端还没构建</h2>
<p>API 已经起来了, 但 <code>dashboard/web/dist/</code> 不存在。在 tracker/ 目录下跑一次:</p>
<pre style="background:#f6f6f7;padding:12px 14px;border-radius:8px">npm install
npm run build</pre>
<p>然后刷新这页。改前端时用 <code>npm run dev</code>(热更新, http://localhost:5173, /api 自动代理到这里)。</p>
</body>"""

FOLDER_RE = re.compile(r"^(\d+)\.\s*(.+)$")
# .md files that count as "the note" (first match wins), in priority order
NOTE_NAMES = ["note.md", "explain.md", "motivation.md", "obs1.md", "notes.md"]
ANSWER_FILE = "answer.md"   # 复习用的答案卡: 一句话思路, 和 note.md 的流水账分开


# ---------------------------------------------------------------- scan / db ---
def scan_folders():
    """Yield (id, title, folder) for every '<num>. <title>' folder in the repo."""
    for p in sorted(REPO.iterdir()):
        if not p.is_dir():
            continue
        m = FOLDER_RE.match(p.name)
        if not m:
            continue
        yield int(m.group(1)), m.group(2).strip(), p.name


def read_meta(folder: str) -> dict:
    """Load meta.json for a folder, tolerating missing/broken files."""
    f = REPO / folder / "meta.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def write_meta(folder: str, meta: dict):
    """原子写: 复习模式下这个函数一天要跑几十次, 中途被打断不能留下半个 meta.json。"""
    f = REPO / folder / "meta.json"
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, f)


def fam_level(meta: dict):
    """熟练度 0..4 (0 = L0 英语讲得清, 4 = 完全不会), 缺键 = 还没评 -> None.

    别写成 `int(meta.get("familiarity", 0) or 0)` —— 0 现在是阶梯**顶端**,
    那样会把所有没评过的题静默算成最熟的一档。

    也别用 int() 转: 阶梯允许半档(L1.5), int(1.5) == 1 会把它悄悄升成 L1。
    """
    v = meta.get("familiarity")
    if v is None or v == "":
        return None
    try:
        return fam_num(v)
    except (TypeError, ValueError):
        return None


def fam_num(v):
    """档位数值化: 整数档回 int, 半档(L1.5)回 float —— 写回 meta.json 时
    1 就还是 1 而不是 1.0, 那个文件是手写手读的, 别给它塞小数点。"""
    f = float(v)
    return int(f) if f.is_integer() else f


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


# 列名在这里、在 sync() 的 COLUMNS 里各写一次, INSERT 用显式列名 ——
# 早先是 "INSERT INTO problems VALUES (?,?,...)" 的位置式写法, 加一列只要漏改一处,
# familiarity 就会悄悄挪进 status。别改回去。
SCHEMA = """CREATE TABLE problems(
    id INTEGER PRIMARY KEY,
    title TEXT, folder TEXT,
    structures TEXT, paradigms TEXT, techniques TEXT,
    difficulty TEXT, status TEXT,
    familiarity REAL, complexity TEXT,   -- REAL: 阶梯有半档(L1.5)
    due TEXT, stability REAL, reps INTEGER, last_review TEXT, fsrs_state TEXT,
    paused TEXT,                         -- 暂停复习的起始日期, "" = 没暂停
    cluster TEXT,                        -- 变体簇名, "" = 没挂
    fsrs TEXT                            -- 完整的 fsrs 卡(JSON)。只读站在手机上评分要从它接着算, 见 inbox.py
)"""

COLUMNS = ("id", "title", "folder", "structures", "paradigms", "techniques",
           "difficulty", "status", "familiarity", "complexity",
           "due", "stability", "reps", "last_review", "fsrs_state", "paused", "cluster", "fsrs")


def init_db():
    """(Re)create the index table. Dropping first means schema changes need no migration."""
    with db() as con:
        con.execute("DROP TABLE IF EXISTS problems")
        con.execute(SCHEMA)


def sync():
    """Rebuild the SQLite index from folders + their meta.json."""
    init_db()
    rows = []
    for pid, title, folder in scan_folders():
        m = read_meta(folder)
        f = m.get("fsrs") or {}              # 没有这个 key = 还不是复习卡片
        rows.append(
            (
                pid,
                title,
                folder,
                json.dumps(m.get("structures", []), ensure_ascii=False),
                json.dumps(m.get("paradigms", []), ensure_ascii=False),
                json.dumps(m.get("techniques", []), ensure_ascii=False),
                m.get("difficulty", ""),
                m.get("status", "solved"),
                fam_level(m),                        # 0..4, None = 还没评(缺键)
                json.dumps(m.get("complexity") or {}, ensure_ascii=False),
                f.get("due", ""),                    # "" = 不是卡片, 前端靠这个判断
                float(f.get("stability") or 0),
                int(f.get("reps") or 0),
                f.get("last_review", ""),
                f.get("state", ""),
                m.get("paused") or "",
                m.get("cluster") or "",
                json.dumps(f, ensure_ascii=False),
            )
        )
    cols = ",".join(COLUMNS)
    marks = ",".join("?" * len(COLUMNS))
    with db() as con:
        con.executemany(f"INSERT INTO problems ({cols}) VALUES ({marks})", rows)
    return len(rows)


def _unpack(row):
    d = dict(row)
    for k in ("structures", "paradigms", "techniques"):
        d[k] = json.loads(d[k] or "[]")
    d["complexity"] = json.loads(d["complexity"] or "{}")
    d["fsrs"] = json.loads(d.get("fsrs") or "{}")
    # familiarity 列是 REAL(阶梯有半档), 于是整数档读回来是 2.0 —— 收敛回 2,
    # 否则 API 和静态站导出的 JSON 里整数档全带个小数点。
    if d.get("familiarity") is not None:
        d["familiarity"] = fam_num(d["familiarity"])
    return d


def list_problems():
    with db() as con:
        return [_unpack(r) for r in con.execute("SELECT * FROM problems ORDER BY id")]


def get_detail(pid: int):
    with db() as con:
        r = con.execute("SELECT * FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return None
    d = _unpack(r)
    folder = REPO / d["folder"]
    # all python solutions, sorted for stable tab order
    sols = []
    for f in sorted(folder.glob("*.py")):
        sols.append({"name": f.name, "content": f.read_text(encoding="utf-8", errors="replace")})
    d["solutions"] = sols
    # LeetCode 题面(dashboard/fetch_desc.py 抓的), 没抓过就是空串
    desc = folder / "problem.html"
    d["description"] = desc.read_text(encoding="utf-8", errors="replace") if desc.exists() else ""
    # 可视化: 题目文件夹里手写的 viz.html(自带样式和脚本), 看板在「🎞 可视化」tab 里用 iframe 跑
    viz = folder / "viz.html"
    d["viz"] = viz.read_text(encoding="utf-8", errors="replace") if viz.exists() else ""
    # 讨论记录: dashboard/save_chat.py 从 Claude Code 会话导出的 chat.md, 看板「💬 讨论」tab 渲染成气泡
    chat = folder / "chat.md"
    d["chat"] = chat.read_text(encoding="utf-8", errors="replace") if chat.exists() else ""
    # the note file (existing preferred name, else default note.md)
    note_file = None
    for name in NOTE_NAMES:
        if (folder / name).exists():
            note_file = name
            break
    if note_file is None:
        note_file = "note.md"
    nf = folder / note_file
    d["note_file"] = note_file
    d["note"] = nf.read_text(encoding="utf-8", errors="replace") if nf.exists() else ""
    # 复习界面要的东西随详情一起给, 省一次请求; 静态导出也就自动带上了
    m = read_meta(d["folder"])
    # 答案卡: 自然语言思路。和 note.md 分开 —— note 是随手记的过程, 这个是压缩过的结论
    af = folder / ANSWER_FILE
    d["answer"] = af.read_text(encoding="utf-8", errors="replace") if af.exists() else ""
    # 选择题: 正确的一句话思路 + 3 个"这道题上似是而非"的干扰项(手写在 meta.json 里)
    d["quiz"] = m.get("quiz") or {}
    d["pit"] = m.get("pit") or ""
    d["cluster"] = m.get("cluster") or ""
    # 自定义题(编号 > CUSTOM_BASE)的出处和原题链接; LeetCode 题这两个键一般没有
    d["url"] = m.get("url") or ""
    d["source"] = m.get("source") or ""
    card = m.get("fsrs") or fsrs.new_card()
    d["fsrs"] = card
    d["fsrs_preview"] = fsrs.preview(card, today_str())   # {"1":1,"2":1,"3":2,"4":8} 天
    # 现在打卡会记进哪一半。**判据只写在服务端一处**(attempt_state), 前端照抄这个字段就行 ——
    # 在 JS 里重算一遍迟早会和这边分叉, 而按钮上的预告和真正落盘的那一笔必须是同一个答案。
    d["attempt_next"] = attempt_state(d["id"], d.get("familiarity"))
    return d


def save_note(pid: int, content: str):
    with db() as con:
        r = con.execute("SELECT folder FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return False
    folder = REPO / r["folder"]
    note_file = next((n for n in NOTE_NAMES if (folder / n).exists()), "note.md")
    (folder / note_file).write_text(content, encoding="utf-8")
    return True


def save_answer(pid: int, content: str) -> bool:
    """写复习答案卡(answer.md)。空内容 = 删掉这个文件, 别留个空壳。"""
    with db() as con:
        r = con.execute("SELECT folder FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return False
    f = REPO / r["folder"] / ANSWER_FILE
    if content.strip():
        f.write_text(content, encoding="utf-8")
    elif f.exists():
        f.unlink()
    return True


SOL_NAME_RE = re.compile(r"^[\w\u4e00-\u9fff\-. ]+\.py$")


def sol_path(folder: Path, name: str) -> Path | None:
    """解析一个解法文件名。带路径成分的、非 .py 的一律拒绝(不悄悄改名)，同 note_path。"""
    if name != Path(name).name or not SOL_NAME_RE.match(name):
        return None
    return folder / name


def save_solution(pid: int, name: str, content: str) -> bool:
    """新建或覆盖题目文件夹里的一个 .py 解法。"""
    with db() as con:
        r = con.execute("SELECT folder FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return False
    f = sol_path(REPO / r["folder"], name)
    if f is None:
        return False
    f.write_text(content, encoding="utf-8")
    return True


RUN_TIMEOUT = 20          # 秒; 死循环 / 暴力解跑太久就杀掉
RUN_OUT_CAP = 200_000     # 字符; 循环里 print 刷屏时截断, 别把浏览器撑爆


def run_solution(pid: int, name: str) -> dict | None:
    """在题目文件夹里跑一个 .py(经 run_sol.py 兜底 List / ListNode 之类的名字), 返回输出。
    跑的是磁盘上的文件 —— 前端在跑之前先存盘。"""
    with db() as con:
        r = con.execute("SELECT folder FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return None
    folder = REPO / r["folder"]
    f = sol_path(folder, name)
    if f is None or not f.is_file():
        return {"ok": False, "error": "没有这个 .py"}
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1",
           "PYTHONDONTWRITEBYTECODE": "1"}
    t0 = time.perf_counter()
    try:
        p = subprocess.run(
            [sys.executable, str(HERE / "run_sol.py"), f.name],
            cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=RUN_TIMEOUT,
        )
        code, out, err, timed_out = p.returncode, p.stdout, p.stderr, False
    except subprocess.TimeoutExpired as e:
        code, out, err, timed_out = None, e.stdout or b"", e.stderr or b"", True
    ms = round((time.perf_counter() - t0) * 1000)

    def dec(b: bytes) -> str:
        s = b.decode("utf-8", errors="replace")
        return s if len(s) <= RUN_OUT_CAP else s[:RUN_OUT_CAP] + "\n… (输出太长, 截断了)"

    return {"ok": True, "code": code, "timeout": timed_out, "ms": ms,
            "stdout": dec(out), "stderr": dec(err)}


# ---- 💬 讨论 tab 里直接问 Claude: 调本机的 Claude Code (`claude -p`), 用它现有的登录和额度 ----
# 在 leetcode/ 根目录跑: .claude/skills(面试官模式等) 和 auto-memory 都挂在这个项目上,
# 会话也记在 ~/.claude/projects/<这个项目>/ 下 —— save_chat.py 扫的就是那儿, 两边写出来的 key 一致。
CLAUDE_BIN = shutil.which("claude")
WORKSPACE = REPO.parent
CHAT_TIMEOUT = 600                       # 秒; 一轮回答(含它自己读文件 / 跑对拍)最多这么久
CHAT_TOOLS = "Read,Grep,Glob,Skill,Bash"  # 只开这几个内置工具, MCP 一律不加载
# 自动放行的: 读文件 + 跑 python(面试官模式要写暴力解对拍)。别的 Bash 命令在 -p 里直接被拒
CHAT_ALLOWED = ["Read", "Grep", "Glob", "Skill", "Bash(python *)", "Bash(python3 *)"]
SESSION_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_CHAT_LOCK = threading.Lock()            # chat.md 读改写


def chat_system_prompt(pid: int, title: str, folder: str) -> str:
    return (
        f"用户在本地 LeetCode 看板的「💬 讨论」tab 里和你聊, 正在看的题是 {pid}. {title}。\n"
        f"题目文件夹: tracker/{folder}/ —— problem.html 是题面, *.py 是用户的解法, "
        f"note.md 是笔记, answer.md 是压缩过的思路卡。问到用户的代码 / 思路时先用 Read 看对应文件, 别凭空猜。\n"
        "回答用中文, 简洁; 讨论代码时沿用用户自己的变量名和写法。"
        "用户要求面试官模式 / hint 时按 interviewer skill 来。你在这里只能读文件和跑 python, 不能改用户的文件。"
    )


def _tool_arg(name: str, inp: dict) -> str:
    """工具调用在气泡里显示成一行, 挑最能说明它在干嘛的那个参数"""
    for k in ("file_path", "pattern", "skill", "command", "path"):
        if inp.get(k):
            v = str(inp[k]).replace(str(WORKSPACE) + os.sep, "")
            return v if len(v) <= 120 else v[:117] + "…"
    return ""


def save_chat_session(folder: Path, sid: str) -> str:
    """把 Claude Code 记下的这个会话(全部轮次)写进题目文件夹的 chat.md, 返回新的 chat.md。
    key 和 save_chat.py 的算法一样(会话前 8 位 / 第一条用户消息前 8 位), 以后重跑 save_chat 也是原地替换。"""
    f = folder / "chat.md"
    hits = list((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl"))
    if hits:
        ts = save_chat.turns(hits[0])
        first = next((t for t in ts if t[0] == "user"), None)
        if first and any(t[0] == "bot" for t in ts):
            key, day = f"{sid[:8]}/{first[2][:8]}", first[3][:10]
            with _CHAT_LOCK:
                save_chat.merge(f, {key: (day, save_chat.render(key, day, ts))})
    return f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""


def chat_stream(pid: int, message: str, session: str | None, emit):
    """跑一轮 `claude -p`, 边出字边 emit({t: text|tool|session|error|done, ...})。
    emit 抛 OSError(浏览器那头关了)就杀掉进程。"""
    with db() as con:
        r = con.execute("SELECT title, folder FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return emit({"t": "error", "s": "没有这道题"})
    if not CLAUDE_BIN:
        return emit({"t": "error", "s": "PATH 里找不到 claude —— 先装 Claude Code 并登录一次"})
    cmd = [CLAUDE_BIN, "-p", "--output-format", "stream-json", "--include-partial-messages",
           "--verbose", "--tools", CHAT_TOOLS, "--strict-mcp-config",
           "--allowedTools", ",".join(CHAT_ALLOWED),
           "--append-system-prompt", chat_system_prompt(pid, r["title"], r["folder"])]
    if session:
        cmd += ["--resume", session]
    # 消息走 stdin, 不拼进命令行: 免得 Windows 上引号 / 换行转义出岔子
    proc = subprocess.Popen(cmd, cwd=WORKSPACE, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    err_lines = []
    threading.Thread(target=lambda: err_lines.extend(proc.stderr), daemon=True).start()
    timed_out = threading.Event()

    def kill_on_timeout():
        timed_out.set()
        proc.kill()
    watchdog = threading.Timer(CHAT_TIMEOUT, kill_on_timeout)
    watchdog.start()
    sid, said, failed = session, False, None
    try:
        proc.stdin.write(message.encode("utf-8"))
        proc.stdin.close()
        for line in proc.stdout:
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                continue
            if o.get("session_id") and o["session_id"] != sid:
                sid = o["session_id"]
                emit({"t": "session", "id": sid})
            if o.get("parent_tool_use_id"):          # 子 agent 内部的流, 不往气泡里刷
                continue
            typ = o.get("type")
            if typ == "stream_event":
                ev = o.get("event") or {}
                if ev.get("type") == "content_block_start" and \
                        (ev.get("content_block") or {}).get("type") == "text" and said:
                    emit({"t": "text", "s": "\n\n"})  # 工具调用前后的两段话分开
                elif ev.get("type") == "content_block_delta" and \
                        (ev.get("delta") or {}).get("type") == "text_delta":
                    emit({"t": "text", "s": ev["delta"]["text"]})
                    said = True
            elif typ == "assistant":
                for b in (o.get("message") or {}).get("content") or []:
                    if b.get("type") == "tool_use":
                        emit({"t": "tool", "name": b.get("name", ""),
                              "arg": _tool_arg(b.get("name", ""), b.get("input") or {})})
            elif typ == "result" and o.get("is_error"):
                failed = o.get("result") or o.get("subtype") or "出错了"
        proc.wait()
    except OSError:
        proc.kill()
        return
    finally:
        watchdog.cancel()
    if timed_out.is_set():
        failed = f"超过 {CHAT_TIMEOUT} 秒, 已终止"
    elif proc.returncode != 0 and not failed:
        tail = b"".join(err_lines[-5:]).decode("utf-8", errors="replace").strip()
        failed = tail or f"claude 退出码 {proc.returncode}"
    if failed:
        emit({"t": "error", "s": str(failed)[:2000]})
    chat = save_chat_session(REPO / r["folder"], sid) if sid else ""
    emit({"t": "done", "session": sid, "chat": chat})


def struct_slug(name: str) -> str:
    """Filesystem-safe slug for a data-structure name (keeps unicode letters)."""
    s = re.sub(r"[^\w\-]+", "-", name.strip()).strip("-")
    return s or "unnamed"


DOC_DIRS = {"structures": STRUCT_DIR, "paradigms": PARADIGM_DIR}


def get_doc(kind: str, name: str) -> dict | None:
    """通用 trick 文档: kind = structures | paradigms"""
    d = DOC_DIRS.get(kind)
    if d is None:
        return None
    slug = struct_slug(name)
    f = d / (slug + ".md")
    content = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
    _, body = split_frontmatter(content)
    return {"kind": kind, "name": name, "file": f"{kind}/{slug}.md", "content": body}


def split_frontmatter(text: str) -> tuple[str, str]:
    """blog 那边的 VitePress 要 frontmatter(title / layer / order), 看板里不该看到它。
    拆成 (frontmatter 原文含两条 ---, 正文); 没有就是 ("", 原文)。"""
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[: end + 5], text[end + 5 :].lstrip("\n")
    return "", text


def save_doc(kind: str, name: str, content: str) -> bool:
    d = DOC_DIRS.get(kind)
    if d is None:
        return False
    d.mkdir(exist_ok=True)
    f = d / (struct_slug(name) + ".md")
    # 看板里编辑的只是正文, 写回时把原来的 frontmatter 接回去, 不然 blog 构建会少 title
    fm, _ = split_frontmatter(f.read_text(encoding="utf-8")) if f.exists() else ("", "")
    f.write_text(fm + ("\n" if fm else "") + content, encoding="utf-8")
    return True


# --------------------------------------------------------------- notes ----
NOTE_NAME_RE = re.compile(r"^[\w\u4e00-\u9fff\-. ]+\.md$")


def note_path(name: str) -> Path | None:
    """Resolve a notes/ filename. 带路径成分的一律拒绝, 而不是悄悄改名成 basename。"""
    if name != Path(name).name or not NOTE_NAME_RE.match(name):
        return None
    return NOTES_DIR / name


def list_notes() -> list:
    if not NOTES_DIR.exists():
        return []
    out = []
    for f in sorted(NOTES_DIR.glob("*.md")):
        head = ""
        try:                                    # 拿第一行标题当摘要, 读一点就够
            with f.open(encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if line.strip():
                        head = line.strip().lstrip("# ").strip()
                        break
        except OSError:
            pass
        out.append({"file": f.name, "head": head[:80], "size": f.stat().st_size,
                    "mtime": int(f.stat().st_mtime)})
    out.sort(key=lambda n: -n["mtime"])          # 最近改过的排前面
    return out


def get_note(name: str) -> dict | None:
    f = note_path(name)
    if f is None:
        return None
    return {"file": f.name,
            "content": f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""}


def save_note_file(name: str, content: str) -> bool:
    f = note_path(name)
    if f is None:
        return False
    NOTES_DIR.mkdir(exist_ok=True)
    f.write_text(content, encoding="utf-8")
    return True


def append_scratch(text: str) -> dict:
    """随想速记: 追加一条带日期的条目到 notes/scratch.md。"""
    text = text.strip()
    if not text:
        return {"ok": False}
    NOTES_DIR.mkdir(exist_ok=True)
    f = NOTES_DIR / SCRATCH
    stamp = time.strftime("%Y-%m-%d %H:%M")
    body = f.read_text(encoding="utf-8", errors="replace") if f.exists() else "# 随想\n"
    if not body.endswith("\n"):
        body += "\n"
    f.write_text(f"{body}\n## {stamp}\n\n{text}\n", encoding="utf-8")
    return {"ok": True, "file": SCRATCH}


# 还没做过的两种 status: todo = 没看过 / 没想法; idea = 有思路但没做(前端显示在熟练度徽章上)。
# 都不进复习队列、不算弱题, 打卡后自动翻成 solved。mock 抽题不用这个: idea 的题思路已经见过, 不该再抽到。
UNDONE = ("todo", "idea")
LOGGED_FIELDS = ("structures", "paradigms", "techniques", "difficulty", "status", "familiarity", "paused")
LIST_FIELDS = ("structures", "paradigms", "techniques")


def append_edit_log(pid: int, before: dict, after: dict):
    """把这次保存**真正改动**的字段追加成日志行, 一个字段一行。

    meta.json 是覆盖写的, 改完就没了"上一版长什么样" —— git 里那点粒度是
    "一个 commit 一堆题", 重建不出"哪天给哪道题加了 two-pointer"。这里补的就是那条时间轴。

    只记变化: 前端每次都 PATCH 全量字段, 不 diff 的话每保存一次就多几行噪音。
    """
    ts, date = int(time.time()), today_str()
    rows = []
    for k in LOGGED_FIELDS:
        old, cur = before.get(k), after.get(k)
        if old == cur:
            continue
        if k in LIST_FIELDS:
            o, c = list(old or []), list(cur or [])
            rows.append({"ts": ts, "date": date, "id": pid, "field": k,
                         "added": [x for x in c if x not in o],
                         "removed": [x for x in o if x not in c]})
        else:
            rows.append({"ts": ts, "date": date, "id": pid, "field": k,
                         "from": old, "to": cur})
    write_edit_rows(rows)


def write_edit_rows(rows: list):
    if not rows:
        return
    with EDIT_LOG.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def log_problem_created(pid: int):
    """新建题目文件夹也记一行。

    时间轴上"未做 → 进了库"那一步全靠它 —— 没有这行的话, 一道题要等到第一次被打标签
    才会从"未做"里消失, 中间那段"建了但还没碰"就看不见了。
    """
    write_edit_rows([{"ts": int(time.time()), "date": today_str(), "id": pid,
                      "field": "exists", "from": None, "to": True}])


# ---------------------------------------------------- 做题打卡 (attempts) ---
# 为什么要单开一份日志: edits.jsonl 只记**升降档**, 于是"重做一遍 L4 但没升上去"在全库
# 没有任何痕迹。日课要是继续从它算, 唯一的得分方式就是让 familiarity 变好看 —— 挑软柿子、
# 把自己评高, 而真正该做的重做因为"不出成绩"反而被系统惩罚。这份日志记的是**动作**:
# 哪天动手做了哪道题、当时是什么档。效果一概不参与。

def folder_born(pid: int):
    """这道题的文件夹是哪天建的 —— edits.jsonl 里那条 exists: null -> true 的日期。

    按写入顺序取**第一条**(backfill_edits.py 从 git 回填的那截也在里面)。
    找不到就是 None: 日志开写之前就存在的老题, 一律当"很久以前就有了"。
    """
    for e in read_edits():
        if e.get("id") == pid and e.get("field") == "exists" and e.get("to"):
            return e.get("date")
    return None


def attempt_state(pid: int, fam) -> dict:
    """这一笔算哪半边。**先问"以前碰过没有", 再看档位** —— 顺序不能反。

    只看档位会漏一个大洞: 今天点 + 建文件夹、做了一遍、发现完全不会评成 L4, 再打卡 ——
    档位是 4, 于是被算成"复习重做"。新题就这么洗成了复习, reward hack 只是换了个地方。

    反过来"有没有文件夹"也不能单独当判据: 📋 TODO 会**提前**把空文件夹建出来(把题加进
    todo.md 那一刻就建了), 那些题有文件夹、没评档、也确实还没做过, 它们才是真正的新题。

    所以判据是**以前碰过没有**, 文件夹的生日只是它的一个信号:
      new  = 之前没打过卡, 且(从没评过档 或 文件夹是今天才建的)
      redo = 碰过 + 打卡时 L3 / L3.5 / L4
      warm = 其余(打卡时 L0–L2), 记一行但不占额度
    """
    today = today_str()
    seen = any(a.get("id") == pid and a.get("date", "") < today for a in read_attempts())
    born = folder_born(pid)
    first = (not seen) and (fam is None or born == today)
    if first:
        kind = "new"
    elif fam is not None and fam >= 3:
        kind = "redo"
    else:
        kind = "warm"
    return {"kind": kind, "first": first, "born": born, "seen": seen, "fam": fam}


def read_attempts() -> list:
    """attempts.jsonl 全部行: 哪天做了哪道题。"""
    return read_jsonl(ATTEMPT_LOG)


def log_attempt(pid: int, undo: bool = False) -> dict:
    """打一次卡, 或撤销今天这道题的那次。

    **一天一题最多一条** —— 同一道题反复点不该刷出额度, 重复打卡直接返回已有的那条。
    撤销会真的把今天那行删掉(整份重写): 这是留给手滑的, 只能删当天当题这一条,
    历史日期的记录碰不到。
    """
    with db() as con:
        r = con.execute("SELECT folder FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return {"ok": False, "error": "没这道题"}
    today = today_str()
    with _REVIEW_LOCK:   # 和评分/存 meta 同一把锁: 都是"读整个文件 -> 改 -> 写回"
        rows = read_attempts()
        mine = [a for a in rows if a.get("id") == pid and a.get("date") == today]
        if undo:
            if mine:
                keep = [a for a in rows
                        if not (a.get("id") == pid and a.get("date") == today)]
                tmp = ATTEMPT_LOG.with_suffix(".jsonl.tmp")
                tmp.write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in keep),
                               encoding="utf-8")
                os.replace(tmp, ATTEMPT_LOG)
            return {"ok": True, "logged": False, "kind": None}
        if mine:
            return {"ok": True, "logged": True, "dup": True,
                    "kind": mine[0].get("kind"), "fam": mine[0].get("fam")}
        fam = fam_level(read_meta(r["folder"]))
        st = attempt_state(pid, fam)
        # born/seen 一起写进去: 日后想复盘"这一笔当初凭什么算成新题"不用再猜
        row = {"ts": int(time.time()), "date": today, "id": pid,
               "kind": st["kind"], "fam": fam, "born": st["born"], "seen": st["seen"]}
        with ATTEMPT_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        # 做过一遍就不再是 todo / idea —— scaffold 建出来的题是 todo, 不在这里翻的话永远进不了复习队列
        # (2026-10 攒了 58 道做完还挂 todo 的)。undo 不翻回去: 做过的思路不会因为撤销打卡就没见过。
        meta = read_meta(r["folder"])
        promoted = meta.get("status") in UNDONE
        if promoted:
            meta["status"] = "solved"
            write_meta(r["folder"], meta)
    if promoted:
        sync()
    return {"ok": True, "logged": True, "kind": row["kind"], "fam": fam}


ATTEMPT_RESULTS = ("clean", "bug", "wrong-idea")


def set_attempt_result(pid: int, result, attack=None, pit=None) -> dict:
    """给今天这道题的那一笔打卡补上**做成什么样**。

    打卡本身(做没做)和结果分开记: 额度只看做没做, 结果只喂弱题列表。
    result: clean 一次过 / bug 小 bug / wrong-idea 思路错; attack: 这一笔算攻坚额度;
    pit: 这次踩到的坑(自由文本, 一句话)。没打过卡就先打一笔再补。
    """
    if result is not None and result not in ATTEMPT_RESULTS:
        return {"ok": False, "error": "result 只能是 " + " / ".join(ATTEMPT_RESULTS)}
    today = today_str()
    if not any(a.get("id") == pid and a.get("date") == today for a in read_attempts()):
        r = log_attempt(pid)
        if not r.get("ok"):
            return r
    with _REVIEW_LOCK:
        rows = read_attempts()
        hit = None
        for a in rows:
            if a.get("id") == pid and a.get("date") == today:
                hit = a
                if result is not None:
                    a["result"] = result
                if attack is not None:
                    if attack:
                        a["attack"] = True
                    else:
                        a.pop("attack", None)
                if pit is not None:
                    if str(pit).strip():
                        a["pit"] = str(pit).strip()
                    else:
                        a.pop("pit", None)
        tmp = ATTEMPT_LOG.with_suffix(".jsonl.tmp")
        tmp.write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in rows), encoding="utf-8")
        os.replace(tmp, ATTEMPT_LOG)
    return {"ok": True, "attempt": hit}


def set_paused(meta: dict, on: bool, today: str):
    """暂停 / 恢复复习。meta["paused"] 存的是**开始暂停的那天**, 不是布尔。

    暂停期间连 interval 一起冻住: 恢复时把 fsrs 的 due 和 last_review 一起往后推
    "停了多少天"。只推 due 的话, 下次评分算 elapsed_days 会把暂停那段也算进去,
    FSRS 以为你隔了很久才想起来, stability 会被高估;两个一起推, 这张卡就像那几天不存在。
    重复暂停 / 重复恢复都是空操作 —— 前端每次保存都发全量字段, 不能每发一次就重新计时。
    """
    since = meta.get("paused")
    if on:
        if not since:
            meta["paused"] = today
        return
    if not since:
        return
    meta.pop("paused", None)
    try:
        days = (date.fromisoformat(today) - date.fromisoformat(since)).days
    except ValueError:
        return                               # 手改坏了的日期: 只解除暂停, 不动调度
    card = meta.get("fsrs")
    if days <= 0 or not card:
        return
    for k in ("due", "last_review"):
        if card.get(k):
            card[k] = (date.fromisoformat(card[k]) + timedelta(days=days)).isoformat()


def save_meta(pid: int, payload: dict):
    with db() as con:
        r = con.execute("SELECT folder FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return False
    folder = r["folder"]
    with _REVIEW_LOCK:   # meta.json 读改写 + 日志追加, 和评分那条路一样必须串行
        meta = read_meta(folder)
        before = {k: meta.get(k) for k in LOGGED_FIELDS}
        for k in ("structures", "paradigms", "techniques", "difficulty", "status", "complexity", "quiz"):
            if k in payload:
                meta[k] = payload[k]
        # 坑 = 这题真栽过的实现细节(一两行), 揭晓答案时和思路一起翻出来;
        # cluster = 这题属于哪个坑的变体簇(如 sorted-dedup), 攻坚时按簇关坑。空串 = 删掉
        for k in ("pit", "cluster"):
            if k in payload:
                v = str(payload[k] or "").strip()
                if v:
                    meta[k] = v
                else:
                    meta.pop(k, None)
        if "paused" in payload:
            set_paused(meta, bool(payload["paused"]), today_str())
        if "familiarity" in payload:
            # 0 是 L0(英语讲得清), 不是"未评" —— 未评就是没有这个键
            v = payload["familiarity"]
            if v is None or v == "":
                meta.pop("familiarity", None)
            else:
                meta["familiarity"] = fam_num(v)
        write_meta(folder, meta)
        append_edit_log(pid, before, meta)
        sync()  # cheap for small repos; keeps index consistent
    return True


# -------------------------------------------------- plan / progress (grid) ---
def read_plan() -> dict:
    """The coverage x depth curriculum. Hand-edited, so tolerate a broken save."""
    try:
        return json.loads(PLAN.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return {"error": f"plan.json 读不出来: {e}", "groups": [], "tiers": [],
                "stages": [], "phases": [], "targets": []}


# ------------------------------------------------------------------ 复习 ------
def today_str() -> str:
    """本地日期。前端用 toLocaleDateString('sv') 得到同样的格式, 两边都是本地时区。"""
    return time.strftime("%Y-%m-%d")


def append_review_log(entry: dict):
    """追加一行评分记录。

    ⚠️ entry 里的 state/stability/difficulty 是**评分前**的值 —— FSRS 优化器要的就是
    "当时是什么状态、给了什么评分", 记成评分后的值会让以后跑出来的参数悄悄失真。
    """
    with REVIEW_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _label(pid, titles: dict) -> dict:
    # 语法卡的 id 本身就是 "主题/标题", 已经自带人话了, 查不到就用它自己
    return {"id": pid, "title": titles.get(pid) or (pid if isinstance(pid, str) else "?")}


def write_session(body: dict) -> dict:
    """把前端这一轮复习的队列快照落盘(覆盖写)。

    这是**易失状态, 不是数据源** —— 不进 git、不参与 FSRS 调度。前端每次动队列就覆盖一次。
    大部分字段只给浏览器外面(比如我)看"现在队列长什么样"; 唯一会被读回去做决定的是
    `defers`(今天押过队尾的题), 见 review_carry()。
    """
    with db() as con:
        titles = {r["id"]: r["title"] for r in con.execute("SELECT id, title FROM problems")}

    # 题目牌组的 id 是整数, 语法卡的是 "主题/标题" 字符串。别无脑 int() ——
    # 那样整个语法队列会被静默丢光, 快照看着像"队列是空的"。
    deck = body.get("deck") if body.get("deck") in ("problems", "syntax") else "problems"

    def one_id(x):
        if deck == "syntax":
            return x if isinstance(x, str) and x else None
        try:
            return int(x)
        except (TypeError, ValueError):
            return None

    def ids(key, cap=500):
        return [i for i in (one_id(x) for x in (body.get(key) or [])[:cap]) if i is not None]

    cur = one_id(body.get("current"))

    snap = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "open": bool(body.get("open")),
        "deck": deck,
        "mode": body.get("mode") if body.get("mode") in ("fsrs", "order", "random") else "?",
        "done": int(body.get("done") or 0),
        "total": int(body.get("total") or 0),
        "current": _label(cur, titles) if cur is not None else None,
        "queue": [_label(i, titles) for i in ids("queue")],
        # 押到队尾的记录, 按发生顺序, 同一道押两次就出现两次
        "deferred": [_label(i, titles) for i in ids("deferred")],
    }
    # 今天押过队尾的题, 两个牌组分开存。body 只带**当前**牌组的那份, 另一个牌组的
    # 从旧文件原样带过来 —— 否则切到语法卡一同步, 题目那边押过的就被覆盖没了。
    # 日期不是今天的整份作废, 过了零点自动清零。
    today = today_str()
    old = read_session().get("defers") or {}
    defers = {k: (old.get(k) or []) if old.get("date") == today else [] for k in ("problems", "syntax")}
    defers[deck] = ids("deferred")
    snap["defers"] = {"date": today, **defers}
    # 原子写: review_carry() 会读它, 读到写了一半的文件就等于把今天押过的全丢了
    tmp = SESSION_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, SESSION_FILE)
    return {"ok": True}


def read_session() -> dict:
    try:
        return json.loads(SESSION_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"open": False, "queue": [], "deferred": [], "note": "还没有过复习会话"}


def review_carry(deck: str) -> dict:
    """今天这一轮里, 关掉面板再打开时不该丢的两类题。

    前端的队列每次开面板都现算(到期 + 没进过复习的), 这两类在现算里会走样:
    - deferred: 押过队尾的。没评分所以还在队里, 但会回到按 due 排的原位 —— 押了等于没押。
                来源是 session.json 的 defers(押队尾不写 reviews.jsonl, 见 README)。
    - again:    今天**最后一次**评分是 1 的。评完 due 已经是明天, 现算根本不会把它排进来,
                可会话内的约定是"忘了就今天再问一遍"。来源是 reviews.jsonl, 不用另记。
                看"最后一次"是因为评 1 之后重问又评了 3 的, 就不该再回来。
    前端拿到后只做重排/追加, 不在现算队列里、也不在牌组里的 id 一律忽略。
    """
    today = today_str()
    d = read_session().get("defers") or {}
    deferred = (d.get(deck) or []) if d.get("date") == today else []
    last = {}                                   # id -> 今天最后一次的评分, 按那一次的时间排序
    for e in read_jsonl(REVIEW_LOG):
        if e.get("date") != today or (e.get("deck") or "problems") != deck:
            continue
        last.pop(e.get("id"), None)             # 先删再插, 让 dict 顺序跟着最后一次走
        last[e.get("id")] = e.get("rating")
    again = [i for i, r in last.items() if r == 1 and i is not None]
    return {"date": today, "deferred": deferred, "again": again}


def review_card(pid: int, rating: int):
    """评一次分: 更新 meta.json 的 fsrs 字段 + 追加日志 + 重建索引。整段串行。"""
    with _REVIEW_LOCK:
        res = _review_problem(pid, rating, today_str())
        if res:
            sync()
        return res


def _review_problem(pid: int, rating: int, today: str, extra: dict | None = None):
    """评分的本体, **调用方持有 _REVIEW_LOCK**, 不重建索引。

    today 是 FSRS 按哪天算; extra 并进日志那一行 —— 手机上评的(inbox.py)靠它带上
    eid / 真实的 ts 和 date, 本地评的不传。
    """
    with db() as con:
        r = con.execute("SELECT folder FROM problems WHERE id=?", (pid,)).fetchone()
    if not r:
        return None
    folder = r["folder"]
    meta = read_meta(folder)
    before = meta.get("fsrs") or fsrs.new_card()
    card, interval = fsrs.review(before, rating, today)

    meta["fsrs"] = card
    write_meta(folder, meta)

    last = before.get("last_review") or ""
    append_review_log({
        "ts": int(time.time()),
        "date": today,
        "id": pid,
        "rating": rating,
        # --- 评分前的状态 ---
        "state": before.get("state", "new"),
        "elapsed_days": (
            (date.fromisoformat(today) - date.fromisoformat(last)).days if last else None
        ),
        "stability": before.get("stability"),
        "difficulty": before.get("difficulty"),
        # --- 评分后 ---
        "new_stability": card["stability"],
        "new_difficulty": card["difficulty"],
        "interval": interval,
        "due": card["due"],
        **(extra or {}),
    })
    return {"ok": True, "id": pid, "interval": interval, "due": card["due"],
            "card": card, "preview": fsrs.preview(card, today)}


def reset_card(pid: int) -> bool:
    """退回成非卡片(删掉 meta 里的 fsrs)。日志不动 —— 那是历史, 不该被抹。"""
    with _REVIEW_LOCK:
        with db() as con:
            r = con.execute("SELECT folder FROM problems WHERE id=?", (pid,)).fetchone()
        if not r:
            return False
        meta = read_meta(r["folder"])
        if "fsrs" in meta:
            del meta["fsrs"]
            write_meta(r["folder"], meta)
            sync()
        return True


# ------------------------------------------------------- 语法卡组(第二牌组) ---
# 内容和调度都在 syntax.py, 这里只负责"加锁"和"翻译成 HTTP" —— 和题目牌组共用
# 同一把 _REVIEW_LOCK, 因为两边都会往 reviews.jsonl 追行。

def syntax_list() -> dict:
    return syntax.list_cards(today_str())


def syntax_review(cid: str, rating: int):
    with _REVIEW_LOCK:
        return syntax.review_card(cid, rating, today_str())


def syntax_reset(cid: str) -> bool:
    with _REVIEW_LOCK:
        return syntax.reset_card(cid)


def syntax_save_back(cid: str, content: str) -> bool:
    with _REVIEW_LOCK:
        return syntax.save_back(cid, content)


# ------------------------------------------------ 手机上的复习记录(inbox) ---
# 只读站连上 GitHub 之后, 评分 / 暂停 / 批注记成事件推到 data 分支(见 inbox.py 顶部)。
# 这里把还没落过的按发生顺序重放进真相源, 和本地评分走同一个 _review_problem / syntax.review_card。
_INBOX_STATE = {"last": None}      # 上一次跑的结果, 给 /api/sync 和启动日志看


def _fsrs_day(ev_date: str, last_review: str) -> str:
    """FSRS 按哪天算。一般就是手机上评分那天; 但要是本机在那之后已经评过这张卡
    (事件晚到了), 按那天算会得到负的间隔 —— 退到上次复习那天, 当成同一天又评了一次。
    前端 lib/inbox.ts 的 applyEvent 是同一条规则, 两边算出来的 due 才对得上。"""
    return max(ev_date, last_review or "")


def _apply_event(e: dict) -> str:
    """落一条事件, 返回写进账本的 result。调用方持有 _REVIEW_LOCK。"""
    extra = {"ts": int(e["ts"]), "date": e["date"], "eid": e["eid"], "src": "sync"}
    if e.get("device"):
        extra["device"] = str(e["device"])[:40]
    op, deck, cid = e["op"], e["deck"], e["id"]

    if op == "rate" and deck == "problems":
        with db() as con:
            r = con.execute("SELECT folder FROM problems WHERE id=?", (cid,)).fetchone()
        if not r:
            return "missing"
        last = (read_meta(r["folder"]).get("fsrs") or {}).get("last_review", "")
        res = _review_problem(cid, e["rating"], _fsrs_day(e["date"], last), extra)
        return "ok" if res else "missing"

    if op == "rate":                                   # 语法卡
        last = (syntax.load_state().get(cid) or {}).get("last_review", "")
        res = syntax.review_card(cid, e["rating"], _fsrs_day(e["date"], last), extra)
        return "ok" if res else "missing"              # 多半是改了卡标题(= 换了 id)

    if op == "pause":
        if deck != "problems":
            return "skip"                              # 语法卡没有暂停
        with db() as con:
            r = con.execute("SELECT folder FROM problems WHERE id=?", (cid,)).fetchone()
        if not r:
            return "missing"
        meta = read_meta(r["folder"])
        old = meta.get("paused")
        set_paused(meta, True, e["date"])              # 已经在暂停 = 空操作
        if meta.get("paused") != old:
            write_meta(r["folder"], meta)
            write_edit_rows([{"ts": int(e["ts"]), "date": e["date"], "id": cid, "field": "paused",
                              "from": old, "to": meta["paused"], "eid": e["eid"]}])
        return "ok"

    if op == "comment":
        res = card_comments.add(deck, cid, str(e.get("title") or ""), str(e.get("text") or ""),
                                cid=e["eid"], ts=int(e["ts"]), day=e["date"])
        return "ok" if res.get("ok") else "skip"
    return "skip"


def ingest_inbox(fetch_first: bool = True) -> dict:
    """拉 data 分支 -> 落还没落过的事件 -> 记账本 -> 重建索引。可以反复跑。"""
    err = inbox.fetch() if fetch_first else ""
    events = inbox.read_remote()
    with _REVIEW_LOCK:
        todo = inbox.pending(events, inbox.applied_eids())
        rows, counts = [], {}
        for e in todo:
            try:
                result = _apply_event(e)
            except Exception as ex:                    # 一条坏了不连累后面的; 不进账本, 下次再试
                print(f"[inbox] {e.get('eid')} 落不下去: {ex!r}", file=sys.stderr)
                continue
            rows.append(inbox.ledger_row(e, result))
            counts[result] = counts.get(result, 0) + 1
        inbox.append_ledger(rows)
        if rows:
            sync()
    res = {"fetch_error": err, "remote": len(events), "applied": len(rows), "results": counts,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    _INBOX_STATE["last"] = res
    return res


def read_jsonl(path: Path) -> list:
    """把一个只追加的日志整个读出来。

    坏行(写了一半/手改坏了)直接跳过而不是报错 —— 一行读不动不该让整页图表打不开。
    返回的每条都是当初写进去的那个 dict 原样。
    """
    if not path.exists():
        return []
    out = []
    try:
        with path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    e = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(e, dict) and e.get("date"):
                    out.append(e)
    except OSError:
        return []
    return out


def read_reviews() -> list:
    """reviews.jsonl 全部行, 给 📈 进度用。"""
    return read_jsonl(REVIEW_LOG)


def read_edits() -> list:
    """edits.jsonl 全部行: 标签/难度/状态的改动时间轴。"""
    return read_jsonl(EDIT_LOG)


def read_lists() -> dict:
    """题单定义(Blind 75 等), 纯静态数据。进度由前端拿 /api/problems 现算, 这里不重复一份状态。"""
    f = HERE / "lists.json"
    if not f.exists():
        return {"lists": {}, "premium": []}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"lists": {}, "premium": []}


# ------------------------------------------------------------ 弱题 / 攻坚 ----
def weak_list() -> dict:
    """弱题 = 做过(status 不是 todo / idea)且当前熟练度 L3 / L3.5 / L4。

    以前按「忘过 ≥2 次 / 最近一次打卡不是 clean」算, 结果挂满了 L1 / L2:
    打卡大多不填 result, lapses 只增不减, 新题第一遍出 bug 也算 —— 关不掉的都是信号缺失, 不是真弱。
    已关 = 打卡记录里曾经是 L3+、现在降到 L2.5 及以上的题。
    暂停复习(meta.paused)的题不进攻坚 —— 太刁钻、不值得攻的就暂停, 单独数一个 paused。
    """
    hist_max = {}                            # 每题打卡时记过的最差档位
    for a in read_attempts():
        f = a.get("fam")
        if f is not None:
            hist_max[a.get("id")] = max(hist_max.get(a.get("id"), 0), fam_num(f))
    open_, closed, paused = [], [], []
    for pid, title, folder in scan_folders():
        m = read_meta(folder)
        if m.get("status") in UNDONE:
            continue
        fam = fam_level(m)
        if fam is None:
            continue
        row = {"id": pid, "title": title, "fam": fam, "pit": m.get("pit") or "",
               "cluster": m.get("cluster") or "", "why": f"L{fam:g}"}
        if fam >= 3 and m.get("paused"):
            row["paused"] = m["paused"]
            paused.append(row)
        elif fam >= 3:
            open_.append(row)
        elif hist_max.get(pid, 0) >= 3:
            row["why"] = f"L{hist_max[pid]:g} → L{fam:g}"
            closed.append(row)
    key = lambda r: (-r["fam"], r["id"])
    return {"open": sorted(open_, key=key), "closed": sorted(closed, key=key),
            "paused": sorted(paused, key=key)}


# ------------------------------------------------------------ mock 抽题 ----
def read_mocks() -> list:
    return read_jsonl(MOCK_LOG)


def _write_mocks(rows: list):
    tmp = MOCK_LOG.with_suffix(".jsonl.tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    os.replace(tmp, MOCK_LOG)


def mock_pool() -> list:
    """没见过的题: NeetCode 150 里没做过的 medium + 其他题单里没做过的 medium(砍掉的组除外)。

    排除: 会员题、plan.topics 里的专题题(自己排, 不给 mock 抽)、以前 mock 抽到过的。
    """
    plan = read_plan()
    lists = read_lists()
    # 建了文件夹但 status 还是 todo、也从没打过卡的题, 其实还没见过 —— 照样可以抽
    touched = {a.get("id") for a in read_attempts()}
    have = {pid for pid, _, folder in scan_folders()
            if pid in touched or read_meta(folder).get("status", "solved") != "todo"}
    prem = set(lists.get("premium") or [])
    # 专题(plan.topics)里的题自己排, 不给 mock 抽
    infra = {x[0] for t in plan.get("topics", []) for sec in t.get("sections", []) for x in sec.get("problems", [])}
    drawn = {p.get("id") for r in read_mocks() for p in r.get("problems", [])}
    skip = have | prem | infra | drawn
    low = {g["name"] for g in plan.get("groups", []) if g.get("low")}
    pool = {}
    for g in plan.get("groups", []):
        if g.get("low"):                      # 砍掉的组不抽 —— mock 要测的是计划里的东西
            continue
        for p in g.get("problems", []):
            if p[0] not in skip and (len(p) < 3 or p[2] == "medium"):
                pool[p[0]] = {"id": p[0], "title": p[1], "src": "NeetCode 150 · " + g["name"]}
    maps = {d["name"]: d.get("map") or {} for d in (plan.get("extras") or {}).get("lists", [])}
    for name, d in (lists.get("lists") or {}).items():
        for cat, items in (d.get("categories") or {}).items():
            if maps.get(name, {}).get(cat) in low:
                continue
            for it in items:
                if it[0] not in skip and it[0] not in pool:
                    pool[it[0]] = {"id": it[0], "title": it[1], "src": name + " · " + cat}
    return list(pool.values())


def company_pool(name: str) -> list:
    """公司加权: 题单 name 里的全部题, 做没做过、抽没抽过都不管, 只去掉会员题。
    每题第三项是抽样权重(lists.json 里算好的, 见那份题单的 note), 没有就按 1 算。"""
    lists = read_lists()
    prem = set(lists.get("premium") or [])
    d = (lists.get("lists") or {}).get(name) or {}
    pool = {}
    for cat, items in (d.get("categories") or {}).items():
        for it in items:
            if it[0] not in prem and it[0] not in pool:
                w = float(it[2]) if len(it) > 2 else 1.0
                pool[it[0]] = {"id": it[0], "title": it[1], "src": name + " · " + cat, "w": w}
    return list(pool.values())


def draw_mock(mode: str = "unseen") -> dict:
    """两种 mock:
    unseen  —— 题单里没见过的题, 均匀抽 count 道 medium(plan.mock)
    company —— plan.mock.company.list 那份公司题单, 按频率权重抽, 不管见没见过;
               mix = ["medium", "hard"] 就每个难度各一道
    """
    import random
    plan = read_plan()
    cfg = plan.get("mock") or {}
    if mode == "company":
        cfg = {**cfg, **(cfg.get("company") or {})}
        if not cfg.get("list"):
            return {"ok": False, "error": "plan.json mock.company.list 没填公司题单"}
        pool = company_pool(cfg["list"])
    else:
        mode = "unseen"
        cfg = {**cfg, "mix": []}
        pool = mock_pool()
    k = int(cfg.get("count") or 2)
    try:                                        # 题号 -> slug/难度, 有缓存就不联网
        idx = {x["id"]: x for x in scaffold.load_index()}
    except Exception:
        idx = {}
    def take(cand, n):                          # 按 w 加权、不放回地抽 n 道
        cand, out = list(cand), []
        for _ in range(n):
            p = random.choices(cand, weights=[c.get("w", 1.0) for c in cand])[0]
            out.append(p)
            cand.remove(p)
        return out

    def diff(p):
        return str((idx.get(p["id"]) or {}).get("difficulty", "")).lower()

    # plan.mock.mix = ["medium", "hard"]: 每个难度各抽一道, 按这个顺序出题(count 跟着 mix 走)
    mix = [str(m).lower() for m in (cfg.get("mix") or [])]
    if mix:
        if not idx:
            return {"ok": False, "error": "拿不到题目清单, 分不出难度 —— 联网后再抽"}
        pick = []
        for m in mix:
            cand = [p for p in pool if diff(p) == m and p not in pick]
            if not cand:
                return {"ok": False, "error": f"{m} 题不够抽了"}
            pick += take(cand, 1)
    else:
        # 其他题单的题没标难度 —— 有清单时只留 medium, 和 NeetCode 那半边同一个难度带
        if idx:
            pool = [p for p in pool if diff(p) == "medium"]
        if len(pool) < k:
            return {"ok": False, "error": "没见过的题不够抽了"}
        pick = take(pool, k)
    for p in pick:
        p.pop("w", None)                        # 权重只在抽的时候用, 不进 mock.jsonl
        x = idx.get(p["id"]) or {}
        p["slug"] = x.get("slug") or ""
        p["difficulty"] = x.get("difficulty") or ""
    row = {"mid": time.strftime("%Y%m%d-%H%M%S"), "ts": int(time.time()), "date": today_str(),
           "mode": mode, "minutes": int(cfg.get("minutes") or 25), "problems": pick, "results": {}}
    with _REVIEW_LOCK:
        with MOCK_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"ok": True, "mock": row, "pool": len(pool)}


def mock_result(mid: str, pid: int, ac, pattern) -> dict:
    """记一道: ac = 限时内 AC 了没; pattern = 范式判断对了没。两个都能单独改。"""
    with _REVIEW_LOCK:
        rows = read_mocks()
        hit = next((r for r in rows if r.get("mid") == mid), None)
        if not hit or not any(p.get("id") == pid for p in hit.get("problems", [])):
            return {"ok": False, "error": "没这轮 / 这轮没这题"}
        res = hit.setdefault("results", {}).setdefault(str(pid), {})
        if ac is not None:
            res["ac"] = bool(ac)
        if pattern is not None:
            res["pattern"] = bool(pattern)
        _write_mocks(rows)
    out = {"ok": True, "mock": hit}
    if ac is not None:                          # 记了 AC(✓/✗ 都算)= 今天做过这题 → 顺手打卡
        out["attempt"] = _mock_punch(pid)
    return out


def _mock_punch(pid: int) -> dict:
    """mock 做完的题算进今天的打卡。没文件夹先建(抓题面), 打卡本身一天一题只记一条, 重复点不会多记。
    失败不影响 mock 结果已经记上 —— 只把原因带回去给前端提示。"""
    created = False
    if not scaffold.find_folder(pid):
        try:
            r = scaffold.create_problem(str(pid))
        except scaffold.ScaffoldError as e:
            return {"ok": False, "error": f"建文件夹失败, 没打上卡: {e}"}
        created = bool(r.get("created"))
        if created:
            with _REVIEW_LOCK:
                log_problem_created(pid)
            sync()
    r = log_attempt(pid)
    r["created"] = created
    return r


def mock_drop(mid: str) -> dict:
    """撤掉一轮(抽错了/没开始做)。抽到过的题跟着放回题池。"""
    with _REVIEW_LOCK:
        rows = read_mocks()
        keep = [r for r in rows if r.get("mid") != mid]
        if len(keep) == len(rows):
            return {"ok": False, "error": "没这轮"}
        _write_mocks(keep)
    return {"ok": True}



# ------------------------------------------------------------------ 讲题 ------
# 每天从经典题单里抽两道已经熟(L1 / L1.5 / L2)的题, 开口讲一遍 —— L0 那一档就是「英语讲得清」。
# 跟 mock 分开记: mock 量的是没见过的题能不能做对, 这里量的是会的题讲不讲得清, 混一起两边的周统计都会脏。
EXPLAIN_LIST = "Blind 75"
EXPLAIN_LEVELS = (1, 2)       # 闭区间, 半档 1.5 也算
EXPLAIN_COUNT = 2


def read_explains() -> list:
    return read_jsonl(EXPLAIN_LOG)


def _write_explains(rows: list):
    tmp = EXPLAIN_LOG.with_suffix(".jsonl.tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    os.replace(tmp, EXPLAIN_LOG)


def explain_pool() -> list:
    """EXPLAIN_LIST 里当前熟练度落在 EXPLAIN_LEVELS 的题(暂停的不要)。熟练度现读 meta.json,
    升到 L0 / 掉到 L2.5 以下的题自然出池。"""
    lists = read_lists()
    d = (lists.get("lists") or {}).get(EXPLAIN_LIST) or {}
    want = {}
    for cat, items in (d.get("categories") or {}).items():
        for it in items:
            want.setdefault(it[0], (it[1], cat))
    lo, hi = EXPLAIN_LEVELS
    out = []
    for pid, _, folder in scan_folders():
        if pid not in want:
            continue
        m = read_meta(folder)
        fam = fam_level(m)
        if fam is None or not (lo <= fam <= hi) or m.get("paused"):
            continue
        title, cat = want[pid]
        out.append({"id": pid, "title": m.get("title") or title, "src": f"{EXPLAIN_LIST} · {cat}",
                    "fam": fam, "slug": m.get("slug") or ""})
    return out


def explain_state() -> dict:
    rows = read_explains()
    pool = explain_pool()
    stat = {}
    for r in rows:
        for p in r.get("problems", []):
            s = stat.setdefault(p["id"], {"n": 0, "clear": 0})
            s["n"] += 1
            if (r.get("results") or {}).get(str(p["id"])) is True:
                s["clear"] += 1
    done = sum(1 for p in pool if stat.get(p["id"], {}).get("clear"))
    return {"rows": rows, "pool": len(pool), "cleared": done,
            "list": EXPLAIN_LIST, "levels": list(EXPLAIN_LEVELS), "count": EXPLAIN_COUNT}


def draw_explain() -> dict:
    """抽今天的讲题。一天一轮: 今天已经抽过就原样返回(要换先 drop)。
    排序 = (讲清楚过几次, 被抽过几次, 随机): 没讲清楚过的先来, 卡住的题下一轮还会优先回来。"""
    import random
    today = today_str()
    with _REVIEW_LOCK:
        rows = read_explains()
        hit = next((r for r in rows if r.get("date") == today), None)
        if hit:
            return {"ok": True, "row": hit, "again": True}
        pool = explain_pool()
        if len(pool) < EXPLAIN_COUNT:
            return {"ok": False, "error": f"{EXPLAIN_LIST} 里 L{EXPLAIN_LEVELS[0]}–L{EXPLAIN_LEVELS[1]} 的题不够 {EXPLAIN_COUNT} 道"}
        n, clear = {}, {}
        for r in rows:
            for p in r.get("problems", []):
                n[p["id"]] = n.get(p["id"], 0) + 1
                if (r.get("results") or {}).get(str(p["id"])) is True:
                    clear[p["id"]] = clear.get(p["id"], 0) + 1
        pool.sort(key=lambda p: (clear.get(p["id"], 0), n.get(p["id"], 0), random.random()))
        pick = pool[:EXPLAIN_COUNT]
        try:
            idx = {x["id"]: x for x in scaffold.load_index()}
        except Exception:
            idx = {}
        for p in pick:
            x = idx.get(p["id"]) or {}
            p["slug"] = p["slug"] or x.get("slug") or ""
            p["difficulty"] = x.get("difficulty") or ""
        row = {"date": today, "ts": int(time.time()), "problems": pick, "results": {}}
        with EXPLAIN_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"ok": True, "row": row}


def explain_result(day: str, pid: int, clear) -> dict:
    """记一道讲得怎么样: True = 讲清楚了, False = 卡住了, None = 清掉重记。不碰 familiarity —— 升不升 L0 自己判断。"""
    with _REVIEW_LOCK:
        rows = read_explains()
        hit = next((r for r in rows if r.get("date") == day), None)
        if not hit or not any(p.get("id") == pid for p in hit.get("problems", [])):
            return {"ok": False, "error": "没这天 / 这天没这题"}
        res = hit.setdefault("results", {})
        if clear is None:
            res.pop(str(pid), None)
        else:
            res[str(pid)] = bool(clear)
        _write_explains(rows)
    return {"ok": True, "row": hit}


def explain_drop(day: str) -> dict:
    """撤掉某天那一轮(想换题)。题放回池子, 下次 draw 重抽。"""
    with _REVIEW_LOCK:
        rows = read_explains()
        keep = [r for r in rows if r.get("date") != day]
        if len(keep) == len(rows):
            return {"ok": False, "error": "没这天"}
        _write_explains(keep)
    return {"ok": True}

# ------------------------------------------------------------------- http ----
class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        # 本地开发站, 一切都现读磁盘。不给缓存留余地 —— 否则浏览器可能拿旧的
        # index.html 配新的 app.js, 前端引用一个还不存在的元素就整页起不来。
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _body_json(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def _local_json_request(self) -> bool:
        """「▶ 运行」会执行代码, 只放行本机看板页面发来的请求:
        - Content-Type 必须是 JSON: 别的网站跨域发 JSON 要先过预检(OPTIONS), 这里不应答, 浏览器就拦了
        - Host 必须是 localhost / 127.0.0.1: 挡 DNS rebinding
        - 带 Origin 的话也必须是本机(Vite 开发服务器 5173 也算)"""
        local = re.compile(r"^(localhost|127\.0\.0\.1)(:\d+)?$")
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return False
        if not local.match(self.headers.get("Host") or ""):
            return False
        origin = self.headers.get("Origin")
        if origin is not None:
            m = re.match(r"^https?://([^/]+)$", origin)
            if not m or not local.match(m.group(1)):
                return False
        return True

    def _static(self, path):
        """前端产物: dashboard/web/dist/ (tracker/ 目录下 `npm run build` 生成)。只认 dist 里面的文件。"""
        if not (WEB_DIST / "index.html").is_file():
            return self._send(503, NO_BUILD_PAGE, "text/html; charset=utf-8")
        rel = "index.html" if path in ("/", "/index.html") else unquote(path).lstrip("/")
        f = (WEB_DIST / rel).resolve()
        if not f.is_relative_to(WEB_DIST.resolve()) or not f.is_file():
            return self._send(404, {"error": "not found"})
        # 不信 mimetypes: Windows 注册表常把 .js 登记成 text/plain, 浏览器会拒绝执行 module script
        ctype = STATIC_TYPES.get(f.suffix) or mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        return self._send(200, f.read_bytes(), ctype)

    def do_GET(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            return self._static(path)
        if path == "/api/problems":
            return self._send(200, list_problems())
        if path == "/api/plan":
            return self._send(200, read_plan())
        if path == "/api/lists":
            return self._send(200, read_lists())
        if path == "/api/review/session":
            return self._send(200, read_session())
        if path == "/api/review/carry":
            deck = (parse_qs(urlparse(self.path).query).get("deck") or ["problems"])[0]
            if deck not in ("problems", "syntax"):
                return self._send(400, {"error": "bad deck"})
            return self._send(200, review_carry(deck))
        if path == "/api/syntax":
            return self._send(200, syntax_list())
        if path == "/api/card-comments":
            return self._send(200, {"comments": card_comments.read_all()})
        if path == "/api/reviews":
            return self._send(200, {"reviews": read_reviews()})
        if path == "/api/edits":
            return self._send(200, {"edits": read_edits()})
        if path == "/api/attempts":
            return self._send(200, {"attempts": read_attempts()})
        if path == "/api/weak":
            return self._send(200, weak_list())
        if path == "/api/mock":
            return self._send(200, {"mocks": read_mocks()})
        if path == "/api/explain":
            return self._send(200, explain_state())
        if path == "/api/notes":
            return self._send(200, list_notes())
        m = re.match(r"^/api/notes/(.+)$", path)
        if m:
            n = get_note(unquote(m.group(1)))
            return self._send(200, n) if n else self._send(400, {"error": "bad name"})
        m = re.match(r"^/api/problems/(\d+)$", path)
        if m:
            d = get_detail(int(m.group(1)))
            return self._send(200, d) if d else self._send(404, {"error": "not found"})
        m = re.match(r"^/api/(structures|paradigms)/(.+)$", path)
        if m:
            d = get_doc(m.group(1), unquote(m.group(2)))
            return self._send(200, d) if d else self._send(404, {"error": "bad kind"})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/sync":
            # 顺手把手机上的复习记录拉下来落盘(要联网; 失败了照样重建索引)
            got = ingest_inbox()
            return self._send(200, {"synced": sync(), "inbox": got})
        if path == "/api/attempts":
            # 「做了一遍」打卡。op=undo 撤销今天这道题的那一次(手滑用)。
            body = self._body_json()
            try:
                pid = int(body.get("id"))
            except (TypeError, ValueError):
                return self._send(400, {"ok": False, "error": "缺 id"})
            if body.get("op") == "result":
                return self._send(200, set_attempt_result(pid, body.get("result"),
                                                          body.get("attack"), body.get("pit")))
            return self._send(200, log_attempt(pid, body.get("op") == "undo"))
        if path == "/api/mock":
            body = self._body_json()
            op = body.get("op")
            if op == "draw":
                return self._send(200, draw_mock(str(body.get("mode") or "unseen")))
            if op == "drop":
                return self._send(200, mock_drop(str(body.get("mid") or "")))
            if op == "result":
                try:
                    pid = int(body.get("id"))
                except (TypeError, ValueError):
                    return self._send(400, {"ok": False, "error": "缺 id"})
                return self._send(200, mock_result(str(body.get("mid") or ""), pid,
                                                   body.get("ac"), body.get("pattern")))
            return self._send(400, {"ok": False, "error": "op 只能是 draw / result / drop"})
        if path == "/api/explain":
            body = self._body_json()
            op = body.get("op")
            if op == "draw":
                return self._send(200, draw_explain())
            if op == "drop":
                return self._send(200, explain_drop(str(body.get("date") or "")))
            if op == "result":
                try:
                    pid = int(body.get("id"))
                except (TypeError, ValueError):
                    return self._send(400, {"ok": False, "error": "缺 id"})
                return self._send(200, explain_result(str(body.get("date") or ""), pid, body.get("clear")))
            return self._send(400, {"ok": False, "error": "op 只能是 draw / result / drop"})
        if path == "/api/scratch":
            return self._send(200, append_scratch(self._body_json().get("text", "")))
        if path == "/api/review/session":
            return self._send(200, write_session(self._body_json()))
        if path == "/api/card-comments":
            # {deck, id, title, text} 记一条; {op: "delete", cid} 撤回一条还没处理的
            body = self._body_json()
            if body.get("op") == "delete":
                return self._send(200, card_comments.delete(str(body.get("cid") or "")))
            return self._send(200, card_comments.add(body.get("deck"), body.get("id"),
                                                     str(body.get("title") or ""), body.get("text", "")))
        m = re.match(r"^/api/problems/(\d+)/run$", path)
        if m:
            if not self._local_json_request():
                return self._send(403, {"ok": False, "error": "只接受本机看板发来的请求"})
            res = run_solution(int(m.group(1)), str(self._body_json().get("name") or ""))
            return self._send(200, res) if res else self._send(404, {"ok": False, "error": "not found"})
        m = re.match(r"^/api/review/(\d+)$", path)
        if m:
            pid = int(m.group(1))
            body = self._body_json()
            if body.get("op") == "reset":
                return self._send(200, {"ok": reset_card(pid)})
            try:
                rating = int(body.get("rating", 0))
            except (TypeError, ValueError):
                rating = 0
            if rating not in (1, 2, 3, 4):
                return self._send(400, {"ok": False, "error": "rating 必须是 1..4"})
            res = review_card(pid, rating)
            return self._send(200, res) if res else self._send(404, {"ok": False, "error": "not found"})
        if path == "/api/syntax/review":
            # 语法卡的 id 是 "主题/标题"(带中文和空格), 塞不进 URL 路径, 所以走 body
            body = self._body_json()
            cid = str(body.get("id") or "")
            if not cid:
                return self._send(400, {"ok": False, "error": "缺 id"})
            if body.get("op") == "reset":
                return self._send(200, {"ok": syntax_reset(cid)})
            try:
                rating = int(body.get("rating", 0))
            except (TypeError, ValueError):
                rating = 0
            if rating not in (1, 2, 3, 4):
                return self._send(400, {"ok": False, "error": "rating 必须是 1..4"})
            res = syntax_review(cid, rating)
            return self._send(200, res) if res else self._send(404, {"ok": False, "error": "没这张卡"})
        m = re.match(r"^/api/problems/(\d+)/chat$", path)
        if m:
            # 「💬 讨论」里问 Claude: SSE 流式回字。会起 claude 进程(能读文件、跑 python), 只给本机页面用
            if not self._local_json_request():
                return self._send(403, {"error": "local only"})
            body = self._body_json()
            msg = str(body.get("message") or "").strip()
            sess = body.get("session") or None
            if not msg or (sess and not SESSION_RE.match(str(sess))):
                return self._send(400, {"error": "bad request"})
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()

            def emit(o):
                self.wfile.write(f"data: {json.dumps(o, ensure_ascii=False)}\n\n".encode("utf-8"))
                self.wfile.flush()
            try:
                chat_stream(int(m.group(1)), msg, sess, emit)
            except OSError:
                pass                                 # 浏览器那头断了
            return
        if path == "/api/problems":
            # 给题号或题名, 拉题面 + 建空 sol.py/note.md, 然后立刻进索引表
            try:
                r = scaffold.create_problem(self._body_json().get("query", ""))
            except scaffold.ScaffoldError as e:
                return self._send(400, {"ok": False, "error": str(e)})
            if r.get("created"):
                with _REVIEW_LOCK:
                    log_problem_created(int(r["id"]))
                sync()
            return self._send(200, r)
        self._send(404, {"error": "not found"})

    def do_PUT(self):
        path = urlparse(self.path).path
        if path == "/api/syntax/card":
            body = self._body_json()
            ok = syntax_save_back(str(body.get("id") or ""), body.get("content", ""))
            return self._send(200 if ok else 400, {"ok": ok})
        m = re.match(r"^/api/problems/(\d+)/note$", path)
        if m:
            ok = save_note(int(m.group(1)), self._body_json().get("content", ""))
            return self._send(200 if ok else 404, {"ok": ok})
        m = re.match(r"^/api/problems/(\d+)/solutions/(.+)$", path)
        if m:
            ok = save_solution(int(m.group(1)), unquote(m.group(2)),
                               self._body_json().get("content", ""))
            return self._send(200 if ok else 400, {"ok": ok})
        m = re.match(r"^/api/problems/(\d+)/answer$", path)
        if m:
            ok = save_answer(int(m.group(1)), self._body_json().get("content", ""))
            return self._send(200 if ok else 404, {"ok": ok})
        m = re.match(r"^/api/problems/(\d+)/meta$", path)
        if m:
            ok = save_meta(int(m.group(1)), self._body_json())
            return self._send(200 if ok else 404, {"ok": ok})
        m = re.match(r"^/api/(structures|paradigms)/(.+)$", path)
        if m:
            ok = save_doc(m.group(1), unquote(m.group(2)), self._body_json().get("content", ""))
            return self._send(200 if ok else 404, {"ok": ok})
        m = re.match(r"^/api/notes/(.+)$", path)
        if m:
            ok = save_note_file(unquote(m.group(1)), self._body_json().get("content", ""))
            return self._send(200 if ok else 400, {"ok": ok})
        self._send(404, {"error": "not found"})

    def log_message(self, *a):  # quieter console
        pass


def _ingest_at_startup():
    res = ingest_inbox()
    if res["fetch_error"]:
        print(f"[inbox] {res['fetch_error']}")
    if res["applied"]:
        print(f"[inbox] 落了 {res['applied']} 条手机上的复习记录 {res['results']} —— 记得 commit")


def main():
    n = sync()
    print(f"indexed {n} problems -> {DB.name}")
    # 拉手机上的复习记录要 git fetch, 放后台线程, 不拖慢启动
    threading.Thread(target=_ingest_at_startup, daemon=True).start()
    print(f"serving  http://localhost:{PORT}   (Ctrl+C to stop)")
    if not (WEB_DIST / "index.html").is_file():
        print("⚠ 前端还没构建 —— 在 tracker/ 目录下跑 `npm install && npm run build`, 或者 `npm run dev` 走热更新")
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
        sys.exit(0)


if __name__ == "__main__":
    main()
