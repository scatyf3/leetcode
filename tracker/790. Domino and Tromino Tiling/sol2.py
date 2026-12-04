class Solution:
    def numTilings(self, n: int) -> int:
        MOD = 10**9 + 7
        # dp[i] possible ways of length=i
        dp = [0 for i in range(n+1)]
        g = [0 for i in range(n+1)]
        if n==0:
            return 0
        if n==1:
            return 1
        dp[1]=1
        dp[2]=2
        # dp[3]=5
        g[1]=1
        g[2]=g[1]+dp[1]
        # g[3]=dp[2]
        for i in range(3,n+1):
            dp[i]=(dp[i-1]+dp[i-2]+2*g[i-2])%MOD
            g[i]=(g[i-1]+dp[i-1])%MOD
        return dp[n]