class Solution:
    def minMutation(self, startGene: str, endGene: str, bank: list[str]) -> int:
        # start => bank => endGene
        # graph?
        def distance(str1,str2):
            # given 2 string, check if it is valid mutation(1 char diff)
            n = len(str1)
            cnt=0
            # print(str1,str2)
            for i in range(n):
                if str1[i]!=str2[i]:
                    # print(str1[i],str2[i])
                    cnt+=1
            return cnt

        # precompute start's distance with band inside bank
        g = {}
        n=len(bank)
        end=-1
        # indeg=[0 for i in range(n)]
        for src in range(n):
            for tgt in range(n):
                if src!=tgt:
                    dis=distance(bank[src],bank[tgt])
                    if dis==1:
                        if src in g:
                            g[src].append((tgt,dis))
                        else:
                            g[src]=[(tgt,dis)]
                        # indeg[tgt]+=1
                if bank[tgt]==endGene:
                    end=tgt
        if end==-1: # no end
            # print('no end')
            return -1
        # print(g) # {0: [1, 2], 1: [0], 2: [0]}
        
        start=[]
        for dst in range(n):
            if distance(startGene,bank[dst])==1:
                start.append((dst,1))
        # print(start,min_dis)
        if len(start)==0: # no end
            # print('no end')
            return -1
        # print(start,min_dis) # 2 2
        q = deque(start)
        
        res=float("+inf")
        visited={}
        while q:
            curr_node,curr_dis=q.popleft()
            visited[curr_node]=curr_dis
            if curr_node==end:
                # print(curr_dis)
                res=min(res,curr_dis)
                # print(res)
            if curr_node in g:
                for next_node,next_dis in g[curr_node]:
                    #indeg[next_node]-=1
                    #if indeg[next_node]==0:
                    if next_node not in visited or visited[curr_node]>curr_dis+next_dis:
                        q.append((next_node,curr_dis+next_dis))
        if res==float("+inf"):
            return -1
        # print(res)
        return res
