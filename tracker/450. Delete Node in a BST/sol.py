class Solution:
    def deleteNode(self, root: TreeNode | None, key: int) -> TreeNode | None:
        # Contract: return the root of this subtree AFTER deleting key.
        if root is None:
            return None                              # empty subtree / key not found

        # ---- Step 1: key is in a child subtree -> recurse, then re-link ----
        if key < root.val:
            root.left = self.deleteNode(root.left,key)   # recurse left; parent re-links itself
        elif key > root.val:
            root.right = self.deleteNode(root.right,key)  
        else:
            # ---- Step 2: root IS the node to delete ----
            if root.left is None:
                return root.right                          # leaf or only-right-child
            if root.right is None:
                return root.left                           # only-left-child

            # Two children: find successor = min of right subtree
            succ = root.right
            while succ.left:
                succ = succ.left
            root.val = succ.val                          # copy successor's value up
            root.right = self.deleteNode(root.right,succ.val)                        # delete the successor from right subtree

        return root  # this subtree's root (unchanged node)