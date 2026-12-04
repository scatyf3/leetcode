"""看板「▶ 运行」用的启动器: python run_sol.py <题目文件夹里的 .py>

LeetCode 上复制下来的解法通常没 import typing, ListNode / TreeNode 也只在注释里,
直接 `python sol.py` 会 NameError。这里先把这些名字塞进 builtins, 再按 __main__ 跑那个文件,
所以文件末尾的 `if __name__ == "__main__":` 自测(对拍 / assert)照常执行。
文件自己 import 或自己定义了同名的东西, 以文件里的为准(builtins 只是兜底)。
"""
import builtins
import runpy
import sys
import typing


class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

    def __repr__(self):
        vals, node, seen = [], self, set()
        while node and id(node) not in seen and len(vals) < 50:
            seen.add(id(node))
            vals.append(repr(node.val))
            node = node.next
        return "ListNode[" + " -> ".join(vals) + (" -> ..." if node else "") + "]"


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self):
        return f"TreeNode({self.val!r})"


for name in ("List", "Optional", "Dict", "Set", "Tuple", "Deque"):
    setattr(builtins, name, getattr(typing, name))
builtins.ListNode = ListNode
builtins.TreeNode = TreeNode

if __name__ == "__main__":
    path = sys.argv[1]
    sys.argv = sys.argv[1:]
    # 和 `python sol.py` 一样: 脚本所在目录排 sys.path 第一位(同文件夹里的模块能 import),
    # 而不是 dashboard/ —— 免得解法里的 import 撞上看板自己的模块
    sys.path[0] = str(__import__("pathlib").Path(path).resolve().parent)
    runpy.run_path(path, run_name="__main__")
