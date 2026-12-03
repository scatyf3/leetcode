class Solution:
    def numOfWays(self, n: int) -> int:
        MOD=10**9 + 7
        # 固定12个组合per row, hardcode
        index_to_color = {
            0: "RYR", 1: "RYG", 2: "RGR", 3: "RGY",
            4: "YRY", 5: "YRG", 6: "YGR", 7: "YGY",
            8: "GRY", 9: "GRG", 10: "GYR", 11: "GYG",
        }
        state=[1 for _ in range(12)]
        S=12
        for i in range(n-1):
            next_state=[0 for _ in range(12)]
            # 12x12
            for prev in range(S):
                for curr in range(S):
                    prev_str=index_to_color[prev]
                    curr_str=index_to_color[curr]
                    # compare
                    not_near=False
                    for i in range(3):
                        if prev_str[i]==curr_str[i]:
                            not_near=True
                    if not not_near:
                        next_state[curr]=(next_state[curr]+state[prev])%MOD
            state=next_state

        return sum(state)%MOD
