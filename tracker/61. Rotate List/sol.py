class Solution:
    def rotateRight(self, head: ListNode | None, k: int) -> ListNode | None:
        if head is None or head.next is None:
            return head

        # ① 先走一遍：求长度 n，顺便拿到原尾巴
        #    （就是把你后面找 late_reverse_tail 的那个 while 挪到这里）
        n = 1
        tail = head
        while tail.next:
            tail = tail.next
            n += 1

        # ② 取模 + 真正的 edge case
        k = k%n
        if k==0:
            return head

        # ③ 你原来的循环，只改停止条件；去掉 curr is None 那个分支
        curr = head
        cnt = 0
        
        while cnt < (n-k-1):
            curr = curr.next
            cnt += 1

        pre_reverse = curr
        late_reverse = curr.next      # ② 保证了这里一定不是 None
        pre_reverse.next = None       # remove link

        # ④ update link：tail - head（不用再单独找 late_reverse_tail 了）
        tail.next = head

        return late_reverse