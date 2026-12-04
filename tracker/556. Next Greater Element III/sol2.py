class Solution:
    def nextGreaterElement(self, n: int) -> int:
        # to array
        digits = [int(c) for c in str(n)]
        if len(digits)<=1:
            return -1
        # find start of decrease
        len_d = len(digits)
        for i in range(len_d-1,0,-1):
            if digits[i]>digits[i-1]:
                break
        print(digits[i],digits[i-1])
        
        if i-1==0 and digits[i]<=digits[i-1]:
            return -1
        # swap with prev largest
        # find
        j = len_d - 1
        while digits[j] <= digits[i-1]:
            j -= 1
                
        digits[i-1],digits[j]=digits[j],digits[i-1]
        # print(digits)
        # reorder to increase
        l=i
        r=len_d-1
        while l<=r:
            if digits[l]>digits[r]:
                digits[l],digits[r]= digits[r],digits[l]
            l+=1
            r-=1
        # print(digits)
        res = int(''.join(map(str, digits)))
        if res>2**31-1:
            return -1

        return res
        