# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def zigzagLevelOrder(self, root: TreeNode | None) -> list[list[int]]:
        # bfs with zigzag order
        q = deque([root])
        next_q = deque()
        
        order=0
        res=[]
        if root is None:
            return []

        while q:
            q_len=len(q)
            curr_layer=deque([])
            for _ in range(q_len):
                curr=q.popleft()
                if curr.left:
                    next_q.append(curr.left)
                if curr.right:
                    next_q.append(curr.right)
                # order只影响insert不影响bfs遍历
                if order==0:
                    curr_layer.append(curr.val)
                else:
                    curr_layer.appendleft(curr.val)
            res.append(list(curr_layer))
            curr_layer.clear()
            q=next_q.copy()
            next_q.clear()
            if order==0:
                order=1
            else:
                order=0
        return res

        