"""
C1 · 2026-11-24 面试复盘 · 字典序最小的矩阵路径 · 第二遍(空白重做)
同题:HackerEarth「The smallest path - 1」。LeetCode 上没有原题,同类题见 note.md

run:
    python sol2.py
先跑固定用例,再拿暴力解(枚举全部路径)随机小矩阵对拍,全过打印 ok,最后打印一个大矩阵的耗时。
"""
import random
import time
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
        valid = set()
        for r in range(m):
            for c in range(n):
                heapq.heappush(h,(grid[r][c],r,c))
                valid.add((r,c))
        cnt=0
        def update_valid(r,c,valid):
            # right up
            for invalid_r in range(r+1,m):
                for invalid_c in range(0,c):
                    if (invalid_r,invalid_c) in valid:
                        valid.remove((invalid_r,invalid_c))
            # left down
            for invalid_r in range(0,r):
                for invalid_c in range(c+1,n):
                    if (invalid_r,invalid_c) in valid:
                        valid.remove((invalid_r,invalid_c))
            return valid
        path = []
        while cnt<m+n-1:
            val,r,c=heapq.heappop(h)
            # add invalid
            if (r,c) in valid:
                valid = update_valid(r,c,valid)
                path.append(val)
                cnt+=1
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

    # 1. 固定用例
    g = [[1, 2, 3],
         [9, 8, 6],
         [5, 4, 7]]
    assert s.smallestPath(g) == [1, 2, 3, 6, 7], s.smallestPath(g)
    assert s.smallestPath([[1]]) == [1]                      # 1x1
    assert s.smallestPath([[3, 1, 2]]) == [1, 2, 3]          # 单行: 只有一条路径
    assert s.smallestPath([[2], [3], [1]]) == [1, 2, 3]      # 单列
    # 1 在右上角: 选了 1 以后, 左下方的格子全都不能再选
    g = [[4, 5, 1],
         [2, 3, 6]]
    assert s.smallestPath(g) == brute(g), (s.smallestPath(g), brute(g))
    # 1 在左下角: 选了 1 以后, 右上方的格子全都不能再选
    g = [[6, 3],
         [5, 4],
         [1, 2]]
    assert s.smallestPath(g) == brute(g), (s.smallestPath(g), brute(g))

    # 2. 随机小矩阵对拍
    random.seed(0)
    for _ in range(500):
        r, c = random.randint(1, 6), random.randint(1, 6)
        g = rand_grid(r, c)
        got, want = s.smallestPath(g), brute(g)
        assert got == want, (g, got, want)
    print("ok")

    # 3. 大矩阵只看耗时 (原题 5000x5000, 这里先用 1000x1000)
    g = rand_grid(1000, 1000)
    t = time.time()
    ans = s.smallestPath(g)
    assert len(ans) == 1999 and ans == sorted(ans)
    print(f"1000x1000: {time.time() - t:.2f}s")
