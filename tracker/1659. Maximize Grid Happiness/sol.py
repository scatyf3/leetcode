from functools import cache
from math import inf

class Solution:
    def getMaxGridHappiness(self, m: int, n: int, introvertsCount: int, extrovertsCount: int) -> int:
        if n > m:
            m, n = n, m
        full = 3 ** n
        top = 3 ** (n - 1)
        base = [0, 120, 40]          # 0 空 / 1 内向 / 2 外向
        pair = [[0, 0, 0],
                [0, -60, -10],       # 空1：内向-内向、内向-外向 这一对的总影响
                [0, -10, 40]]       #      外向-内向、外向-外向

        @cache
        def dp(pos, prof, i, e): # 用tuple写更简略
            #  最近填好的 n 个格子，即编号 pos-n .. pos-1 的格子，各放了什么
            if pos == m * n or (i == 0 and e == 0):
                return 0
            c = pos % n
            up = prof // top                      # top = 3 ** (n - 1)，取最高位
            left = prof % 3 if c > 0 else 0       # 取最低位；c == 0 时没有左邻居，当作空
            best = -inf
            for x in (0, 1, 2): # 枚举当前step
                # continue是跳过当前step但是执行loop
                if x == 1 and i == 0: continue # 想放内向但是已经用完了
                if x == 2 and e == 0: continue # 想放外向但是已经用完了
                gain = base[x]+pair[x][left]+pair[x][up]  # 空4：放 x 带来的收益
                nxt_prof =  (prof * 3 + x) % full        # 空5：推入 x，挤掉最早那一格
                nxt_i = i - (x == 1)
                nxt_e = e - (x == 2)
                best = max(best, gain + dp(pos + 1, nxt_prof, nxt_i, nxt_e))   # 空6：当前收益 + 后面的最优
            return best

        return dp(0, 0, introvertsCount, extrovertsCount)