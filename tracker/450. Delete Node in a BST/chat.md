<!-- chat claudeai/mock-450 2026-12-10 -->

#### 🧑 我

450. Delete Node in a BST — mock interview（英文 voice，Claude 当面试官）。以下是整理后的对话摘要。

#### 🤖 Claude

**Clarify + idea**
- 问了 BST 定义（全局条件，不只是父子）和「能不能只改 val 不改链接」——两个都是好问题，可以 copy successor value。
- 思路：找到 key → 用左子树 max 或右子树 min 顶替。只需要一个，不用两个都找。
- 追问后补全：查找按 BST 性质走 O(h)；leaf 直接删；单孩子返回**孩子节点**（不是 value）。

**Coding — iterative（find + parent）**
1. `dfs` 递归分支 `return tree, dfs(...)` 嵌套 tuple → 改成 `return dfs(tree, tree.left, target)`。
2. 只写了双孩子分支：`del left_node` 不会从树上摘掉节点（值重复）；`node.left is None` 时崩；key 不存在返回 None；没处理删 root。
3. 改成搬 predecessor 节点：没先 detach，删 3 时 `2.left = 2` 成环。
4. 卡住，给了完整 iterative 版 + 最小改动版（加 not-found、0/1 孩子、`left_parent` 追踪 + detach、`parent is None`）。

**Coding — recursive（template 填空）**
- 第一版 4 个 bug：`key > root.val` 递归进了 `root.left`；`root.left is None` 时 `return root.left`；`while succ:` 走过头；`root.right = None` 清空右子树。
- 第二版修了 1、3；剩 `return root.left` 和 `root.right = succ.right`（反例 `[5,3,8,null,null,6,9]` 删 5）。
- 最终：`return root.right` + `root.right = self.deleteNode(root.right, succ.val)`，过。

#### 🤖 Claude

**Debrief**

*Strengths*
- Clarifying questions were good (BST definition; value-copy vs relink).
- High-level idea (left max / right min replaces the node) was right from the start.
- Took hints well and fixed bugs fast once located.

*Main issue*
- Started coding before settling the structure. Find-then-delete needs parent pointers, and that bookkeeping caused most bugs. For tree problems that change links, default to recursion that returns the new subtree root — no parent, no direction flag, no root special case. Use iterative only if asked for O(1) space.

*Smaller things*
- Trace one concrete case per branch before writing it (delete 6, delete root) — would have caught `return root.left` and `succ.right`.
- When stuck, name what you're unsure about ("not sure how to detach the predecessor") instead of "I have no idea" — gives the interviewer something to work with.

*Verdict*: borderline pass with heavy hints. Do a few more link-changing tree problems recursively (e.g. 701 Insert into BST, 669 Trim BST, 1110 Delete Nodes and Return Forest) until the pattern is automatic.

*One-liner for interviews*: "Recurse to the key; if it has ≤1 child return the other child, otherwise copy the in-order successor's value and delete the successor from the right subtree. O(h) time."
