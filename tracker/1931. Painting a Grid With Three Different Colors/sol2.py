class Solution:
    def colorTheGrid(self, m: int, n: int) -> int:
        def check(row1,row2):
            # given 2 col, check if is valid
            size=len(row1)
            for idx in range(size):
                if row1[idx]==row2[idx]:
                    return False
            return True



        def gen_state(m):
            states = []

            def build(col):              # col 是正在填的这一列(list)
                if len(col) == m:
                    states.append(tuple(col))
                    return
                for c in range(3):
                    if col and col[-1] == c:   # 和上一格同色, 跳过
                        continue
                    col.append(c)
                    build(col)
                    col.pop()

            build([])
            state_to_index = {}
            for i, s in enumerate(states):
                state_to_index[s] = i
            return state_to_index,states


        MOD=10**9+7
        state_to_index, states = gen_state(m)
        # using dfs to search if is valid
        k = len(states)
        prev = [1 for i in range(k)]
        curr = [0 for i in range(k)]
        # correct, but dfs is expensive 
        for i in range(n-1):
            for prev_state in states:
                for curr_state in states:
                    if check(prev_state,curr_state):
                        curr[state_to_index[curr_state]]=(curr[state_to_index[curr_state]]+prev[state_to_index[prev_state]])%MOD
            prev=curr
            curr = [0 for i in range(k)]
        return sum(prev)%MOD
        




            
            

