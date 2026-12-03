class Solution:
    def hIndex(self, citations: list[int]) -> int:
        # iterate through citations and compute cumulitve number of paper for each citations
        citations.sort() # not sure how to do O(n), i think direct O(nlogn) is ok
        # find from min to max or binary(?) to cumpute H index according to defination
        n=len(citations)
        for idx,citation in enumerate(citations):
            cnt = n-idx # larger than current
            if citation>=cnt:
                return cnt
        return 0