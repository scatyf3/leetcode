# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def countNodes(self, root: Optional[TreeNode]) -> int:
        def height(node):
            # 只沿最左边一路往下走，数有几层
            h = 0
            while node:
                h += 1
                node = node.left
            return h

        if not root:
            return 0

        lh = height(root.left)
        rh = height(root.right)

        if lh == rh:
            # 情况 A：右子树的最左路径也到了最底层
            # → 哪一边一定是满的？
            return 2**lh + self.countNodes(root.right)
        else:
            # 情况 B：右子树的最左路径没到最底层（lh == rh + 1）
            # → 哪一边一定是满的？它有几层？
            return self.countNodes(root.left) + 2**rh

