"""
C1 · 2026-11-24 面试复盘 · 字典序最小的矩阵路径
同题:HackerEarth「The smallest path - 1」。LeetCode 上没有原题,同类题见 note.md

run:
    python sol.py
自带暴力解(枚举全部路径),随机小矩阵对拍,全过打印 ok。
"""
import random
from itertools import combinations
from typing import List
import heapq


class Solution:
    def smallestPath(self, grid: List[List[int]]) -> List[int]:
        '''
        Input:
        - grid: List[List[int]], r x c, 1 <= r, c <= 5000,
                里面是 1..r*c 的一个排列(每个值恰好出现一次)
        Target:
        从 (0,0) 走到 (r-1,c-1),每步只能向下或向右。
        每条路径把经过的 r+c-1 个值升序排好,按字典序比较,求最小的那条。
        Return:
        最小那条路径排好序的值, 长度 r+c-1
        Output: 例如 [1, 2, 3, 6, 7, 8]
        '''
        m = len(grid)
        n = len(grid[0])
        h = []
        for r in range(m):
            for c in range(n):
                heapq.heappush(h,(grid[r][c],r,c))
        cnt = m+n-1
        path = []
        valid_start = [0] * m        # 每行最左边还能选的列
        valid_end   = [n - 1] * m    # 每行最右边还能选的
        
        while cnt>0:
            val,r,c=heapq.heappop(h)
            if valid_start[r]<=c<=valid_end[r]:
                cnt-=1
                # update valid start/end
                # 上面的行: 只能在 (r,c) 的左上, 所以列不能超过 c
                for k in range(r):
                    valid_end[k] = min(valid_end[k], c)
                # 下面的行: 只能在 (r,c) 的右下, 所以列不能小于 c
                for k in range(r + 1, m):
                    valid_start[k] = max(valid_start[k], c)
                path.append(val)
        return path
        


# ---------------------------------------------------------------- 对拍 ---
def brute(grid: List[List[int]]) -> List[int]:
    """枚举所有路径: 在 r+c-2 步里选哪 r-1 步向下。只用于小矩阵。"""
    r, c = len(grid), len(grid[0])
    best = None
    for downs in combinations(range(r + c - 2), r - 1):
        downs = set(downs)
        i = j = 0
        vals = [grid[0][0]]
        for step in range(r + c - 2):
            if step in downs:
                i += 1
            else:
                j += 1
            vals.append(grid[i][j])
        vals.sort()
        if best is None or vals < best:
            best = vals
    return best


def rand_grid(r: int, c: int) -> List[List[int]]:
    vals = list(range(1, r * c + 1))
    random.shuffle(vals)
    return [vals[i * c:(i + 1) * c] for i in range(r)]


if __name__ == "__main__":
    s = Solution()
    # 自己造的用例(不是原题样例): 1 -> 2 -> 3 一路向右, 再往下只能走 6 -> 7 那一列
    g = [[1, 2, 3],
         [9, 8, 6],
         [5, 4, 7]]
    assert s.smallestPath(g) == brute(g) == [1, 2, 3, 6, 7], s.smallestPath(g)
    assert s.smallestPath([[1]]) == [1]
    assert s.smallestPath([[3, 1, 2]]) == [1, 2, 3]       # 单行: 只有一条路径
    assert s.smallestPath([[2], [3], [1]]) == [1, 2, 3]   # 单列

    random.seed(0)
    for _ in range(500):
        r, c = random.randint(1, 6), random.randint(1, 6)
        g = rand_grid(r, c)
        got, want = s.smallestPath(g), brute(g)
        assert got == want, (g, got, want)
    print("ok")
