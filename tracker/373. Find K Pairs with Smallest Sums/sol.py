import heapq

class Solution:
    def kSmallestPairs(self, nums1: list[int], nums2: list[int], k: int) -> list[list[int]]:
        # 1. 初始化：每一路的“头”进堆
        #    堆里存什么元组？第一个元素必须是用来比大小的值
        n=len(nums1)
        h = [ (nums1[i]+nums2[0],i,0) for i in range(min(n,k) ) ]
        heapq.heapify(h)

        res = []
        # 2. 循环什么时候停？（两个条件）
        while len(h)>0 and len(res)<k:
            val, i, j = heapq.heappop(h)
            res.append( [nums1[i], nums2[j]] )

            # 3. 同一路的下一个元素进堆，注意越界
            if j+1<len(nums2):
                heapq.heappush(h, ( nums1[i]+ nums2[j+1] , i , j+1 ))
        return res