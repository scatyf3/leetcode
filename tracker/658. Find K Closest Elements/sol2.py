class Solution:
    def findClosestElements(self, arr: List[int], k: int, x: int) -> List[int]:
        idx = bisect_left(arr,x)
        # print(idx)
        l=idx-1
        r=idx
        while r-l-1<k:
            if r<len(arr) and l>=0:
                if arr[r]-x<x-arr[l]:
                    r+=1
                else:
                    l-=1
            else:
                if l<0:
                    r+=1
                else:
                    l-=1
        return arr[l+1:r]