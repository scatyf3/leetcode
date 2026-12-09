class Solution:
    def longestOnes(self, nums: list[int], k: int) -> int:
        # 1 and distance => state machine
        # 11 => segement
        # 00 => distance
        # 10 => end of segement
        # 01 => begin of segment

        i=0
        segments=[]
        distance=[]
        cur_seg=0
        cur_dis=0
        stage_start=-1
        stage=-1
        while i<len(nums):
            if stage==-1 and nums[i]==1:
                stage=1
                stage_start=i
                cur_seg+=1
            elif stage==-1 and nums[i]==0:
                stage=0
                cur_dis+=1
                stage_start=i
            elif stage==1 and nums[i]==1:
                cur_seg+=1
            elif stage==1 and nums[i]==0:
                stage=0
                segments.append((stage_start,cur_seg))
                cur_dis=1
                stage_start=i
            elif stage==0 and nums[i]==1:
                stage=1
                distance.append((stage_start,cur_dis))
                cur_segr=1
                stage_start=i
            elif stage==0 and nums[i]==0:
                cur_dis+=1
            else:
                assert False
            i+=1
        # calculate lastest
        if stage==1:
            segments.append((stage_start,cur_seg))
        else:
            distance.append((stage_start,cur_dis))

        # print(segments) # [(0, 3), (6, 4)]
        # print(distance) # [(3, 2), (10, 1)]


                

