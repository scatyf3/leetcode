# C1. 2026-11-24 面试复盘：字典序最小的矩阵路径

适用：下一场面试前过一遍。同类题在看板「专题 → 2026-11-24 面试复盘」里，顺序 778 → 2713 → 1631 → 64。

原题模板在 `sol.py`：解法留空，自带暴力解对拍，`python sol.py` 全过会打印 `ok`。

---

## 题目

r×c 矩阵，r、c 最大 5000，里面是 1..r·c 的一个排列。从左上走到右下，每步只能向下或向右。
每条路径把经过的值升序排好，再按字典序比较，输出最小的那条。样例答案是 `[1,2,3,6,7,8]`。

LeetCode 上没有原题，同一道题在 HackerEarth 上叫 **The smallest path - 1**，题面一样，可以去那边交。

## 当时的思路：DP

每个格子存一个 State（原始 list 加 sorted list），两条路在同一格汇合时只留更优的那条。

- 思路是对的，但每格存一整条前缀，时间和空间都是 O(r·c·(r+c))，5000×5000 跑不动。
- 代码里的 bug：
  - `append` 没有 `return self`，链式调用拿到的是 `None`
  - State 对象在格子之间共享，没拷贝，改一格会改到别的格
  - `biselect_left` 拼错了，应该是 `bisect_left`

## 正解：贪心，O(r·c)

**直觉**：所有路径长度都是 r+c−1，两条路径按排序后的字典序比较，就是看它们在哪个最小的值上分开。所以想让答案最小，就要让 1 尽量在路径上，然后 2，然后 3……

- 按 1 → r·c 的顺序依次试：值 v 的格子如果能和已经选中的格子排成一条从左上到右下的链，就选它。
- 怎么判断能不能成链：每一行维护一个还能选的列区间 `[lo[i], hi[i]]`。v 的列在这个区间里就选，选完更新：
  - v 上面的行，`hi` 收紧到 v 的列（只能在它左边或同一列）
  - v 下面的行，`lo` 收紧到 v 的列（只能在它右边或同一列）
  - v 所在的行不用改
- 值是排列，所以直接用 `pos[v]` 查位置，不用排序。
- 选够 r+c−1 个就停。选中的值本来就是升序的，直接就是答案。

```python
def smallestPath(self, grid: List[List[int]]) -> List[int]:
    r, c = len(grid), len(grid[0])
    pos = [None] * (r * c + 1)          # 值是排列: pos[v] = v 在哪一格, 不用排序
    for i in range(r):
        for j in range(c):
            pos[grid[i][j]] = (i, j)
    lo = [0] * r                        # 第 i 行还能选的列区间 [lo[i], hi[i]]
    hi = [c - 1] * r
    ans = []
    for v in range(1, r * c + 1):       # 从小到大试, 能和已选的点连成链就选
        i, j = pos[v]
        if not (lo[i] <= j <= hi[i]):
            continue
        ans.append(v)
        if len(ans) == r + c - 1:
            break
        for k in range(i):              # 上面的行: 只能在 j 左边(含)
            hi[k] = min(hi[k], j)
        for k in range(i + 1, r):       # 下面的行: 只能在 j 右边(含)
            lo[k] = max(lo[k], j)
    return ans
```

**复杂度**：扫值 O(r·c)；每选一个值要更新 r 行的边界，一共选 r+c−1 次，O(r·(r+c))。r、c 同阶时总共 O(r·c)；r 远大于 c 时先转置，让 r 是短边。空间 O(r·c)，是 `pos` 数组。

Python 里 5000×5000 的 `pos` 是 2500 万个 tuple，内存和时间都很紧。真要过大数据，可以把位置压成一个整数 `i * c + j` 存进 `array('i')`。

---

## 同类题

核心思路：**按值从小到大处理，每次判断加进来之后还能不能连成合法路径**。

| 题 | 练什么 |
|---|---|
| 778 Swim in Rising Water（Hard） | 按值升序把格子放进来，用并查集判断左上和右下是否连通。最接近的「按值贪心 + 可行性检查」 |
| 2713 Maximum Strictly Increasing Cells in a Matrix（Hard） | 按值排序后处理，每行 / 每列维护一个状态，和原题每行维护 `lo / hi` 很像 |
| 1102 Path With Maximum Minimum Value（会员题） | 和 778 一样，方向反过来，从大到小放 |
| 1631 Path With Minimum Effort | 同一类瓶颈路径题，Dijkstra 或二分 + BFS |
| [64 Minimum Path Sum](../64.%20Minimum%20Path%20Sum/note.md) | 只能向下 / 向右的基础 DP，相当于当时 DP 写法的简化版 |
