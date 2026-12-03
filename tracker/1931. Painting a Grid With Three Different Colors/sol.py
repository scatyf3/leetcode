class Solution:
    def colorTheGrid(self, m: int, n: int) -> int:
        '''
        Input:
        - m: int, 1..5, 行数 (短边, 一列有 m 格 -> 用来定义状态)
        - n: int, 1..1000, 列数 (长边, 沿着它做 DP)
        Target: m x n 网格涂 3 色, 相邻 (上下 / 左右) 不同色的方案数, mod 1e9+7
        Return: int
        '''
        MOD = 10**9 + 7

        # ① 一列的所有合法涂法: 从上往下一格一格填, 和上一格同色就跳过
        states = []

        def dfs(cur):
            if len(cur) == m:
                states.append(tuple(cur))
                return
            for c in range(3):
                if cur and c==cur[-1]:                              # TODO 1: 什么时候跳过颜色 c
                    continue
                cur.append(c)
                dfs(cur)
                cur.pop()

        dfs([])
        S = len(states)
        # print(state)

        # ② compat[s] = 能和 states[s] 左右挨着的状态下标
        compat = [[] for _ in range(S)]
        for s in range(S):
            for t in range(S):
                # TODO 2: 同一行都不同色
                # ok我知道这要说啥，但是不会写，用forloop也成
                if all(a != b for a, b in zip(states[s], states[t])):        
                    compat[s].append(t)

        # ③ dp[s] = 涂到当前列、且当前列是 states[s] 的方案数
        dp = [1 for _ in range(S)]                                     # TODO 3: 第 0 列的初值
        for _ in range(n - 1):
            nxt = [0] * S
            for s in range(S):
                for t in compat[s]:
                    nxt[s] = (nxt[s]+dp[t])%MOD       # TODO 4: 从上一列的 t 转移过来
            dp = nxt

        return sum(dp)%MOD                             # TODO 5: 答案
