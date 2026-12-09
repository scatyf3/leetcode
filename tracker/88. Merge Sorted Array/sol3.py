class Solution:
    def merge(self, nums1: list[int], m: int, nums2: list[int], n: int) -> None:
        """
        Do not return anything, modify nums1 in-place instead.
        """
        nums1_valid=m-1
        nums2_valid=n-1
        global_write=m+n-1
        while global_write>=0:
            if nums1_valid>=0 and nums2_valid>=0:
                if nums1[nums1_valid]>=nums2[nums2_valid]:
                    nums1[global_write]=nums1[nums1_valid]
                    nums1_valid-=1
                else:
                    nums1[global_write]=nums2[nums2_valid]
                    nums2_valid-=1
            else:
                if nums2_valid>=0:
                    nums1[global_write]=nums2[nums2_valid]
                    nums2_valid-=1
                else:
                    nums1[global_write]=nums1[nums1_valid]
                    nums1_valid-=1
            global_write-=1
            #print(nums1)
            #print(nums1[global_write])
        
        