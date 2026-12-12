# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def flatten(self, root: TreeNode | None) -> None:
        """
        Do not return anything, modify root in-place instead.
        """
        def dfs(root):
            if root is None:
                return None
            if root.left:
                left_start,left_end = dfs(root.left)
            if root.right:
                right_start,right_end = dfs(root.right)

            if root.left and root.right:
                root.right=left_start
                left_end.right=right_start
                root.left=None
                return root,right_end
            elif root.left and not root.right:
                root.right=left_start
                root.left=None
                return root,left_end
            elif not root.left and root.right:
                root.right=right_start
                root.left=None
                return root,right_end
            else:
                return root,root
        dfs(root)
            
            

        