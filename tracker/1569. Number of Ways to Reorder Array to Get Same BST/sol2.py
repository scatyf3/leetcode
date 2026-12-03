class Solution:
    def numOfWays(self, nums: List[int]) -> int:
        MOD = 10**9 + 7

        def f(arr: List[int]) -> int:
            # 能建出与 arr 相同 BST 的排列数（含 arr 自身）
            if len(arr)==0:                       # base case
                return 1
            root = arr[0]
            left  = [x for x in arr if x < root]   # 保持相对顺序 = π|_L
            right = [x for x in arr if x > root]   # 保持相对顺序 = π|_R
            return comb(len(arr)-1,len(left))*f(left)*f(right) % MOD              # 组合数 × f(左) × f(右)

        return (f(nums) - 1) % MOD
