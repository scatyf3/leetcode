class Solution:
    def possibleBipartition(self, n: int, dislikes: list[list[int]]) -> bool:
        # build graph
        color = [0 for i in range(n+1)]
        g={}
        for src,tgt in dislikes:
            if src in g:
                g[src].append(tgt)
            else:
                g[src]=[tgt]
            if tgt in g:
                g[tgt].append(src)
            else:
                g[tgt]=[src]

        # 1: group1
        # -1: group2
        # 0: not colored
        def bfs(start):
            stage=1
            q = deque([start])
            while q:
                q_len=len(q)
                for _ in range(q_len):
                    curr=q.popleft()
                    color[curr]=stage
                    if curr in g:
                        for next_node in g[curr]:
                            if color[next_node]==0:
                                q.append(next_node)
                            if color[next_node]==stage:
                                return False
                stage=-stage
            return True


        # topo interate, mark as group1 and group2
        for i in range(1,n+1):
            if color[i]==0:
                if bfs(i) is False:
                    return False
        return True
        