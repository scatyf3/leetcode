class Solution:
    def maxAbsValExpr(self, arr1: list[int], arr2: list[int]) -> int:
        n = len(arr1)
        sign = [-1,1]
        res=float("-inf")
        for s1 in sign:
            for s2 in sign:
                max_cand=float("-inf")
                min_cand=float("inf")
                for i in range(n):
                    max_cand=max(s1*arr1[i]+s2*arr2[i]+i,max_cand)
                    min_cand=min(s1*arr1[i]+s2*arr2[i]+i,min_cand)
                res=max(res,max_cand-min_cand)
        return res
