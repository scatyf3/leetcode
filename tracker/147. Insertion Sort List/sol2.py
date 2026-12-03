class Solution:
    def insertionSortList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        dummy = ListNode(-10000)              # 有序链表的头前驱，一开始链表是空的
        node = head                      # 原链表里正在处理的节点

        while node:
            nxt = node.next              # 先存：node 马上要被接到别处

            # 在有序链表里找位置，prev 和 cur 一起走
            # 不变量：prev 和 cur 始终相邻，也就是 prev.next is cur
            prev, cur = dummy, dummy.next # 这里是全新的链表，cur is none
            while cur and cur.val<node.val:     # ① cur 还没走到头，并且 cur 还比 node 小
                prev, cur = cur, cur.next   # ②

            # 循环结束时：prev 是最后一个 < node 的节点，cur 是第一个 ≥ node 的节点（或 None）
            # 把 node 插进 prev 和 cur 中间
            prev.next = node         # ③
            node.next = cur         # ④

            node = nxt

        return dummy.next


        