class Solution:
    def longestOnes(self, nums: list[int], k: int) -> int:
        zeros=0
        l=0
        n=len(nums)
        res = 0
        for r in range(n):
            zeros+=nums[r]==0
            while zeros>k:
                zeros-=nums[l]==0
                l+=1
            res = max(res,r-l+1)
        return res