# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def partition(self, head: ListNode | None, x: int) -> ListNode | None:
        prev_half = ListNode()
        prev_head = prev_half
        second_half = ListNode()
        second_head = second_half
        curr = head
        while curr:
            nxt=curr.next
            if curr.val<x:
                prev_half.next=curr
                prev_half=prev_half.next
                prev_half.next=None 
                # 如果没有这个，还用curr.next就会成环吗，
                # 这里的highlevel idea是我们一直连接，不切断，肯定有差错
            else:
                second_half.next=curr
                second_half=second_half.next
                second_half.next=None
            curr=nxt
        # merge
        prev_half.next=second_head.next
        return prev_head.next