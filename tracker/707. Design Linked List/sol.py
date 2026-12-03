class ListNode:
    def __init__(self, val=0):
        self.val=val
        self.next=None

class MyLinkedList:

    def __init__(self):
        self.head = ListNode()
        self.cnt=0

    def _get(self, index: int) -> ListNode:
        if index>self.cnt:
            return None
        node=self.head
        while index:
            node=node.next
            if node is None:
                return None
            index-=1
        return node

    def get(self, index: int) -> int:
        prev = self._get(index)
        if prev.next:
            return prev.next.val
        else:
            return -1
            

    def addAtHead(self, val: int) -> None:
        prev_head = self.head.next
        curr = ListNode(val)
        self.head.next = curr
        curr.next=prev_head
        self.cnt+=1 


        
    def addAtTail(self, val: int) -> None:
        curr_tail_prev=self._get(self.cnt)
        curr_tail=curr_tail_prev.next
        curr = ListNode(val)
        curr_tail_prev.next=curr
        curr.next=curr_tail
        self.cnt+=1


    def addAtIndex(self, index: int, val: int) -> None:
        if index<=self.cnt:
            prev_node=self._get(index)
            next_node=prev_node.next
            curr = ListNode(val)
            prev_node.next=curr
            curr.next=next_node
            self.cnt+=1 


    def deleteAtIndex(self, index: int) -> None:
        if index<self.cnt:
            prev_node=self._get(index)
            to_remove=prev_node.next
            to_remove_next=to_remove.next
            prev_node.next=to_remove_next
            self.cnt-=1
            