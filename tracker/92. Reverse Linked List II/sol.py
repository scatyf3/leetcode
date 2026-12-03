# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def reverseBetween(self, head: ListNode | None, left: int, right: int) -> ListNode | None:
        if left==right:
            return head
        # find left
        dummy = ListNode(0, head)
        curr = dummy
        cnt=0 # dummy+0 比1好，因为这样会skip掉第一个
        while cnt<left - 1:
            curr=curr.next
            cnt+=1
        prev_left_node=curr
        left_node=prev_left_node.next
        # prev_left_node.next=None # 不要乱断开...
        # find right
        while cnt<right:
            curr=curr.next
            cnt+=1
        right_node=curr
        right_node_next=right_node.next
        # reverse inside
        prev = left_node
        curr = left_node.next
        while curr is not right_node_next:
            nxt=curr.next
            curr.next=prev
            prev=curr
            curr=nxt
        left_node.next=right_node_next
        prev_left_node.next=right_node
        # print(head)
        return dummy.next
