# 147. Insertion Sort List

这道题的思路很简单，但是可能对insert sort和template非常生疏...核心思路很简单：
1. 外围迭代【需要insert的node】
2. 内部迭代前面的prefix，直到找到insert的位置，这里是一个很简单的while循环。这里的key insight是先写好不变项