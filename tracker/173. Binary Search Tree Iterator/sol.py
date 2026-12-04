# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class BSTIterator:

    def __init__(self, root: TreeNode | None):
        # flatten to array
        self.nodes = []
        def _dfs(node):
            # left - root - right
            if node is None:
                return
            else:
                _dfs(node.left)
                self.nodes.append(node.val)
                _dfs(node.right)
        _dfs(root)
        # print(self.nodes)
        # save iter index and total len
        self.idx=0
        self.size=len(self.nodes)

        #O(n) not O(h)

    def next(self) -> int:
        self.idx+=1
        return self.nodes[self.idx-1]
        

    def hasNext(self) -> bool:
        if self.idx>=self.size:
            return False
        else:
            return True
        