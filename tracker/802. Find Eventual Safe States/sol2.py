class Solution:
    def eventualSafeNodes(self, graph: list[list[int]]) -> list[int]:
        # reverse all
        # remove non loop(+not impact by loop) is the safe path via kahn

        revsered_graph = {}
        indeg=[0 for i in range(len(graph))]
        for src,src_lst in enumerate(graph):
            for dst in src_lst:
                if dst in revsered_graph:
                    revsered_graph[dst].append(src)
                else:
                    revsered_graph[dst]=[src]
                indeg[src]+=1
        # print(revsered_graph)
        # {1: [0], 2: [0, 1], 3: [1], 5: [2, 4], 0: [3]}
        # print(indeg)
        # [1, 1, 2, 1, 0, 2, 0]
        res = [idx for idx in range(len(indeg)) if indeg[idx]==0]
        q = deque(res)
        # print(q)
        # deque([4, 6])
        while q:
            cur_node=q.popleft()
            if cur_node in revsered_graph:
                for next_node in revsered_graph[cur_node]:
                    if indeg[next_node]-1==0:
                        q.append(next_node)
                        res.append(next_node)
                    indeg[next_node]-=1
        res.sort()
        return res

        