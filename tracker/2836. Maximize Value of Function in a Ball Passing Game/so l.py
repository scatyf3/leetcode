class Solution:
    def getMaxFunctionValue(self, receiver: List[int], k: int) -> int:
        # cache: give pos and step 2^j, keep (end node, score gained)
        n=len(receiver)
        LOG=k.bit_length()
        nxt=[receiver] # nxt[j][x]: x 走 2^j 步后的位置
        gain=[[receiver[i] for i in range(n)]]  # gain[j][x]: 这 2^j 步收到的分(不含 x,含终点)
        for j in range(LOG-1):
            pn,pg=nxt[-1],gain[-1]
            nxt.append([pn[pn[x]] for x in range(n)])
            gain.append([pg[x] + pg[pn[x]] for x in range(n)])
            
        # print(gain)
        def walk(start,k):
            score=start
            node=start
            j=0
            while k>0:
                if k&1==1:
                    score+=gain[j][node]
                    node=nxt[j][node]
                k=k>>1
                j+=1
            return score

        res=0
        for start in range(n):
            curr=walk(start,k)
            res=max(res,curr)
        return res