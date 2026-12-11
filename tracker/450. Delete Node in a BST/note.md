# 450. Delete Node in a BST

### pass1
mock（12-10，英文，voice），靠大量 hint 才写完，最后用 recursive 版过
1. 思路一开始就对：被删节点用左子树 max / 右子树 min 顶替；三种情况 leaf / 单孩子 / 双孩子
2. 先写「dfs 找节点 + 拿 parent 再删」是坑：parent、左右方向、删 root 全要单独处理，bug 全出在这堆 bookkeeping 上。改链接的树题直接用「递归返回新子树根」：`root.left = self.deleteNode(root.left, key)`，不用 parent
3. `x = None` / `del x` 只是解绑局部变量，树里的指针没变。删节点 = 改 parent 的指针
4. 递归 dfs 返回 tuple 时 `return tree, dfs(...)` 会套娃成 `(5, (5, node3))`，直接 `return dfs(...)`
5. 搬 predecessor 节点前要先把它从原位置摘掉（`pred_parent.right = pred.left`），否则 `2.left = 2` 成环；pred 就是 `node.left` 时单独处理
6. `if root.left is None: return root.right`，别写成 `root.left`（永远返回 None，丢右子树）
7. 找 successor 用 `while succ.left`，不是 `while succ`（会走到 None 再 `.val` 崩）
8. 删 successor 要 `root.right = self.deleteNode(root.right, succ.val)`；`root.right = succ.right` 只在 succ 正好是 `root.right` 时碰巧对（反例 `[5,3,8,null,null,6,9]` 删 5，丢掉 8、9）
9. 写每个分支前先手 trace 一个 case（删 6、删 root），能提前抓住 6、8 两个 bug
