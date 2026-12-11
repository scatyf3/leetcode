这里怎么想到，这里的核心问题是怎么知道我们不需要缓存max/min array?

任何这类问题，你其实都在做一件事：枚举某个决策点，然后向两侧查信息。这里的决策点是"卖出日 i"。定下 i 后你需要两个东西：

卖价：prices[i] —— 当前点，白拿
买价：min(prices[0..i]) —— 只看左边
关键就在这个"只看左边"。

为什么"只看左边"就能砍掉数组
当你从左往右枚举 i 时，左边的信息是逐步积累的：走到 i 时，0..i-1 你已经全部见过了。所以"左边的最小值"完全可以用一个变量边走边滚动更新——它不需要提前算好、也不需要回头查。

这里的区别是不是贪心和dp的区别，贪心依赖当前step信息，dp需要缓存中间step
对
1. 贪心是退化的dp
2. 退化条件是dp状态转移只考虑前一步

一趟同时扫cur idx min和这个gap

## 2026-12-10 英文讲题批改

**判定：讲清楚（✓）**。核心思路说清楚了，主要问题是 dry run 讲到一半卡住。这是练习讲题不是 mock，easy 题直接讲最优解可以；真面试里先用一句话带过暴力解就行。

- 录音：`explain-2026-12-10.mp3`（同文件夹，不进 git）；批改页：https://claude.ai/artifact/6FRKRoCQbaimh6fR3pzbaB
- 结构
  - 缺 clarify：只能买卖一次、必须先买后卖、没利润返回 0
  - （真面试）先用一句话带过暴力解 O(n²)，再讲最优解
  - dry run 卡住：0:36 说完 "711" 停了 3.6 秒，又改口 "seven and seven once"
  - 没说 max_profit 怎么更新，没说 O(1) 空间
  - 暴力解说成了 "two pointer"，应该是 **nested loops**
- 发音：min → mean（短 i 拉长了）· this → dis（th 发成了 d）· Best → buy（尾音 st 吞了）· prices 的复数没发出来
- 用词：issue → **problem** · a array → **an array of prices** · minimal（形容词）→ **minimum** · naively 只能用来说暴力解
- 下次照这个开头讲：
  > We buy once and sell once, later, and return 0 if there's no profit.
  > Brute force tries every buy-sell pair with two nested loops — O(n²).
  > The bottleneck is re-scanning for the lowest price before each day.
  > So we keep a running minimum, cur_min, and on each day compute prices[i] − cur_min, keeping the max. O(n) time, O(1) space.
