class Solution:
    def findRadius(self, houses: list[int], heaters: list[int]) -> int:
        dist = []
        n = len(heaters)
        heaters.sort() # should sort than binary search
        for h in houses:
            nearest_idx = bisect_left(heaters,h)
            # print(nearest_idx)
            if 0<nearest_idx<n:
                dist.append(min(abs(h-heaters[nearest_idx]),abs(h-heaters[nearest_idx-1])))
            elif nearest_idx<=0:
                dist.append(abs(h-heaters[0]))
            else:
                dist.append(abs(h-heaters[n-1]))
        # print(dist)
        return max(dist)
        