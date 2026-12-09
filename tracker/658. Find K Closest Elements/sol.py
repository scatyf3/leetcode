class Solution:
    def findClosestElements(self, arr: List[int], k: int, x: int) -> List[int]:
        idx = bisect_left(arr, x)
        l, r = idx-1, idx         # arr[l] 和 arr[r] 都是候选
        for _ in range(k):
            if r>=len(arr) or (l>=0 and x - arr[l] <= arr[r] - x):
                l -= 1
            else:
                r += 1
        return arr[l+1:r]