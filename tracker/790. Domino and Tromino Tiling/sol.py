class Solution:
    def numTilings(self, n: int) -> int:
        MOD = 10**9 + 7
        f = [0] * max(n + 1, 3)
        f[0], f[1], f[2] = 1, 1, 2       # 前 3 项
        for i in range(3, n + 1):
            f[i]=f[i-1]+f[i-2]+2*sum([f[i-j] for j in range(3,i+1)]) % MOD
        return f[n]