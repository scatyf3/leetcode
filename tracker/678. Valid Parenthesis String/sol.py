class Solution:
    def checkValidString(self, s: str) -> bool:
        # backtracking
        # if num_( == num_) => valid
        # for *, check if it ( or )
        valid=False
        @cache
        def dfs(num_left,idx):
            nonlocal valid
            # print(idx,len(s)-1)
            if num_left<0: # Invalid
                return False
            if idx==len(s): # idx out of range => judge case
                # print(num_left,num_right)
                if num_left==0:
                    # print("change valid to true")
                    return True
                return False
            elif s[idx]=="(":
                return dfs(num_left+1,idx+1)
            elif s[idx]==")":
                return dfs(num_left-1,idx+1)
            else:
                return dfs(num_left-1,idx+1) or dfs(num_left+1,idx+1) or dfs(num_left,idx+1)

        return dfs(0,0)



            
            
