class Solution:
    def buildMatrix(self, k: int, rowConditions: list[list[int]], colConditions: list[list[int]]) -> list[list[int]]:
        # build graph by col and row
        ### row
        row_g = {}
        row_indeg=[0 for i in range(k+1)]
        # above => below
        for above,below in rowConditions:
            if above in row_g:
                row_g[above].append(below)
            else:
                row_g[above]=[below]
            row_indeg[below]+=1
        ### col
        col_g = {}
        col_indeg=[0 for i in range(k+1)]
        # left => right
        for left,right in colConditions:
            if left in col_g:
                col_g[left].append(right)
            else:
                col_g[left]=[right]
            col_indeg[right]+=1
        # print(row_g) {1: [2], 3: [2]}
        # print(row_indeg) [0, 0, 2, 0]
        # print(col_g) {2: [1], 3: [2]}
        # print(col_indeg) [0, 1, 1, 0]
        
        # genrate row view and col view
        row_view = []
        q = deque([i for i in range(1,len(row_indeg)) if (row_indeg[i]==0 and i!=0)])
        # print(q) # deque([1, 3])
        while q:
            cur=q.popleft()
            row_view.append(cur)
            if cur in row_g:
                for next_node in row_g[cur]:
                    row_indeg[next_node]-=1
                    if row_indeg[next_node]==0:
                        q.append(next_node)
        # print(row_view) [1, 3, 2]

        col_view = []
        q = deque([i for i in range(1,len(col_indeg)) if (col_indeg[i]==0 and i!=0)])
        # print(q) # deque([1, 3])
        while q:
            cur=q.popleft()
            col_view.append(cur)
            if cur in col_g:
                for next_node in col_g[cur]:
                    col_indeg[next_node]-=1
                    if col_indeg[next_node]==0:
                        q.append(next_node)
        # print(col_view) [3, 2, 1]
        # check valid
        # print(row_view) # [1, 7, 6, 4, 5, 3, 8, 2]
        # print(col_view) # [1, 4, 5, 6, 8, 2]

        if len(row_view)!=k or len(col_view)!=k:
            return []
        # placement according to col graph and row graph
        placement = [[0,0] for i in range(k+1)]
        for idx,row in enumerate(row_view):
            placement[row][0]=idx
        for idx,col in enumerate(col_view):
            placement[col][1]=idx
        # print(placement) [[0, 0], [0, 2], [2, 1], [1, 0]]
        board = [[0 for i in range(k)] for j in range(k)]
        for idx,pos in enumerate(placement):
            if idx!=0:
                board[pos[0]][pos[1]]=idx
        return board
            
