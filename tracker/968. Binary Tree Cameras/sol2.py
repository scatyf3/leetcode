# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def minCameraCover(self, root: Optional[TreeNode]) -> int:
        # state: empty, has_cam, monitored
        # tree dp from bottom
        # or greedy from down to top(to save number of camera, the leaf must be monitored instead of has_cam)
        empty=0
        has_cam=1
        monitored=2
        cnt=0
        
        def dfs(node):
            nonlocal cnt
            if node is None:
                return monitored
            left_state=dfs(node.left)
            right_state=dfs(node.right)
            if (left_state==empty or right_state==empty):
                # must place
                cnt+=1
                return has_cam
            if right_state==has_cam or left_state==has_cam:
                return monitored
            else:
                return empty
        if dfs(root) == empty:
            cnt += 1
        return cnt

