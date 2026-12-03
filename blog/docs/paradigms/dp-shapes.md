---
title: DP 的形状
status: draft
order: 10.5
alias: []
related: [/paradigms/1d-dp, /paradigms/2d-dp, /advanced/profile-dp, /advanced/bitmask-dp, /advanced/combinatorics]
---

# DP 的形状

> 拿到一道 DP，先数状态有几个下标，再看最后一步枚举的是什么。两步走完就能确定是哪种形状，表怎么开、往哪个方向填、能不能滚动、答案在哪，也就跟着确定了

## 一句话

先数下标，再看最后一步。每道做过的 DP 都恰好落在一片叶子上，每片叶子下面挂着它的常见题型。

## 怎么用

1. **第一步，数下标**：转移过程中哪些量会变，就拿哪些量当下标（1143 的 note）。一个、两个，或者某一维很小、能整体压成一个整数；也可能下标根本不在数组上，在树或者 (n, k) 上。
2. **第二步，看最后一步**：`dp[i]` 由谁推出来？接在前一个后面、往前看固定几格、最后一段可以变长、还是最后放进去的那一件。对上哪种，就落在哪片叶子。
3. **第三步，看题目问什么**：在叶子下面找对应的问法。

记号：小图里实心格是正在算的那一格，浅色格是它依赖的格，箭头是转移方向；题号是绿色的表示做过。

<DpShapes />

## 原理：为什么这样分

| | 为什么 |
|---|---|
| 先数下标 | 「几维 DP」指的是下标有几个，不是每格存几个数（[1d-dp](./1d-dp) §3）。下标个数决定状态有多少，复杂度 = 状态数 × 每个状态枚举几种「最后一步」 |
| 再看最后一步 | 转移就是在枚举最后一步。同样是一个下标，最后一步不一样，`dp[i]` 的口径就不一样，答案的位置也跟着变：以 i 结尾要取 `max(dp)`，前 i 个直接取 `dp[n]` |
| 压成整数单独成一支 | 这一支的状态数是 3ᵐ、2ⁿ 这种量级，由那一维有多小决定，不由序列有多长决定。所以要先看数据范围才认得出来 |

## 每种形状

### 以 i 结尾 {#ending}

**状态**：`dp[i]` = 以 i 结尾的最优　**转移**：接在前面某个 j 后面，或者从 i 重新开始　**答案**：`max(dp)`，不是 `dp[-1]`

**判据**：子结构是连续的一段，转移要用到「接在前一个后面」　**细讲**：[一维 DP](./1d-dp) §2

| 问法 | 解法 | 例题 |
|---|---|---|
| 最大子数组和 | 接上去还是重开：`dp[i] = max(dp[i-1] + x, x)`，滚成标量要另记 `best` | [53](https://leetcode.com/problems/maximum-subarray/) |
| 最大子数组积 | 负数会让最小翻身成最大，每格同时带 `(mx, mn)`，三个候选用旧值一起更新 | [152](https://leetcode.com/problems/maximum-product-subarray/) |
| 最长上升子序列 | 枚举前面所有 `j`；`tails[k]` = 长度 k+1 的最小结尾，二分降到 O(n log n) | [300](https://leetcode.com/problems/longest-increasing-subsequence/) |
| 最长有效括号 | 遇到 `)` 用栈弹出配对的 `(`，再接上它前面那一段的 dp | [32](https://leetcode.com/problems/longest-valid-parentheses/) |

### 线性递推 {#linear}

**状态**：`dp[i]` = 前 i 个的答案　**转移**：只看 `i-1`、`i-2` 这种固定的前几格　**答案**：`dp[n]`；只看前常数格就能滚成几个标量

**判据**：最后一步只有固定几种　**细讲**：[一维 DP](./1d-dp) §3、§5

| 问法 | 解法 | 例题 |
|---|---|---|
| 走法 / 方案数 | `f(n) = f(n-1) + f(n-2)` | [70](https://leetcode.com/problems/climbing-stairs/) |
| 相邻不能同选 | 每格带 `(偷, 不偷)`；首尾相连就拆成「不偷第一间」「不偷最后一间」两趟 | [198](https://leetcode.com/problems/house-robber/) · [213](https://leetcode.com/problems/house-robber-ii/) |
| 一个标量就够 | 滚动最小值、最远可达：DP 退化成扫一遍 | [121](https://leetcode.com/problems/best-time-to-buy-and-sell-stock/) · [55](https://leetcode.com/problems/jump-game/) |
| 两头的信息拼起来 | 前缀一个数组、后缀一个数组，正着反着各扫一遍，再逐位拼 | [238](https://leetcode.com/problems/product-of-array-except-self/) · [42](https://leetcode.com/problems/trapping-rain-water/) |
| 复用更小的答案 | `dp[i] = dp[i >> 1] + (i & 1)` | [338](https://leetcode.com/problems/counting-bits/) |

### 划分 {#partition}

**状态**：`dp[i]` = 前 i 个切完　**转移**：枚举最后一段 `[j, i)`　**答案**：`dp[n]`，表开 `n + 1`，`dp[0]` 是空前缀

**判据**：最后一段的长度可以变　**细讲**：[一维 DP](./1d-dp) §2、§7

| 问法 | 解法 | 例题 |
|---|---|---|
| 能不能切完 | `dp[i] = any(dp[j] and s[j:i] in words)`；下标是字符之间的缝，也能当成缝之间的可达性来搜 | [139](https://leetcode.com/problems/word-break/) |
| 每段 ≤ k，求最大和 | 枚举最后一段的长度 `j ∈ [1, k]`，段内 max 随 `j` 变长边扩边记 | [1043](https://leetcode.com/problems/partition-array-for-maximum-sum/) |
| 切成回文，最少几刀 | 先用区间 DP 算出哪些段是回文，再在上面做划分 | [132](https://leetcode.com/problems/palindrome-partitioning-ii/) |

### 背包 {#knapsack}

**状态**：`dp[c]` = 凑出数额 c　**转移**：枚举最后放进去的那一件，跳回 `c - w`　**答案**：`dp[amount]`，凑不出用哨兵绕开

**判据**：下标不是位置，是数额 / 容量　**细讲**：[一维 DP](./1d-dp) SOP

| 问法 | 解法 | 例题 |
|---|---|---|
| 最少几件，每种无限个 | 完全背包：`dp[c] = min(dp[c - w] + 1)`；279 把平方数当硬币 | [322](https://leetcode.com/problems/coin-change/) · [279](https://leetcode.com/problems/perfect-squares/) |
| 能不能恰好凑出，每件一次 | 0/1 背包：维护能凑出的和的集合，或者容量倒着扫 | [416](https://leetcode.com/problems/partition-equal-subset-sum/) |
| 凑法有几种 | 外层物品、内层容量，数出来的才是组合不是排列 | [518](https://leetcode.com/problems/coin-change-ii/) |

### 网格路径 {#grid}

**状态**：`dp[i][j]` = 走到 `(i, j)`　**转移**：看上、左　**顺序**：行优先、两层正序；能滚成一行

**判据**：两个下标就是网格的行和列　**细讲**：[二维 DP](./2d-dp) §3

| 问法 | 解法 | 例题 |
|---|---|---|
| 路径条数 | 上 + 左，首行首列都是 1；整张表就是杨辉三角，`C(m+n−2, m−1)` | [62](https://leetcode.com/problems/unique-paths/) |
| 最小路径和 | `min(上, 左) + grid[i][j]`，首行首列先单独累加 | [64](https://leetcode.com/problems/minimum-path-sum/) |
| 中间有障碍 | 障碍格直接记 0，其余照旧 | [63](https://leetcode.com/problems/unique-paths-ii/) |

### 两个前缀 {#two-seq}

**状态**：`dp[i][j]` = `a[:i]` 和 `b[:j]`　**转移**：看左、上、左上　**顺序**：表开 `(m+1) × (n+1)`，第 0 行 / 列是空串，取字符用 `i-1`

**判据**：两个串各出一个前缀　**细讲**：[二维 DP](./2d-dp) §4

| 问法 | 解法 | 例题 |
|---|---|---|
| 最长公共子序列 | 相等走左上 + 1，不等 `max(左, 上)` 跳过一个 | [1143](https://leetcode.com/problems/longest-common-subsequence/) |
| 编辑距离 | 哪边的字符被消耗了，哪边的下标就减 1；首行首列是 `j` / `i` | [72](https://leetcode.com/problems/edit-distance/) |
| 最长公共子串 | 必须连续：改成以 i、j 结尾，不等就归 0，答案取整张表的 max | [718](https://leetcode.com/problems/maximum-length-of-repeated-subarray/) |

### 区间 {#interval}

**状态**：`dp[i][j]` = `s[i..j]` 这一段　**转移**：看左下（`dp[i+1][j-1]`）　**顺序**：i 倒序，或按区间长度递增；只用上三角

**判据**：同一个串两头一起往里削　**细讲**：[二维 DP](./2d-dp) §5

| 问法 | 解法 | 例题 |
|---|---|---|
| 回文子串：最长 / 个数 | `s[i] == s[j] and dp[i+1][j-1]`；也能用中心扩展，奇偶两种中心 | [5](https://leetcode.com/problems/longest-palindromic-substring/) · [647](https://leetcode.com/problems/palindromic-substrings/) |
| 最长回文子序列 | 两头相等 + 2，不等就去掉一头取 max | [516](https://leetcode.com/problems/longest-palindromic-subsequence/) |
| 合并 / 戳破一段 | 枚举这一段里最后处理的 `k`，拆成左右两段 | [312](https://leetcode.com/problems/burst-balloons/) |

### 轮廓线 {#profile}

**状态**：`dp[s]` = 当前这一列长成 s　**转移**：上一列的每个 s 推到能和它挨着的 t　**顺序**：沿长边一列一列推

**判据**：网格有一维 ≤ 5，约束只在相邻格子之间　**细讲**：[铺砖 / 轮廓线 DP](../advanced/profile-dp)

| 问法 | 解法 | 例题 |
|---|---|---|
| 铺砖 | 手推交界处有几种形状，状态只有两三个 | [790](https://leetcode.com/problems/domino-and-tromino-tiling/) |
| 网格涂色，相邻不同色 | 先 DFS 枚举一列的合法涂法，再算哪两列能挨着（`compat`） | [1411](https://leetcode.com/problems/number-of-ways-to-paint-n-3-grid/) · [1931](https://leetcode.com/problems/painting-a-grid-with-three-different-colors/) |
| 邻居影响得分 | 逐格推进，轮廓是最近的 n 格 | [1659](https://leetcode.com/problems/maximize-grid-happiness/) |

### 状压 {#bitmask}

**状态**：`dp[mask]` = 选过 mask 里的这些　**转移**：往 mask 里加一个（或一组）　**顺序**：mask 从小到大

**判据**：n ≤ 20 左右，要记「哪些已经用过」　**细讲**：[状压 DP](../advanced/bitmask-dp)

| 问法 | 解法 | 例题 |
|---|---|---|
| 分组 / 装箱，最少几组 | 枚举子集的子集，O(3ⁿ) | [1986](https://leetcode.com/problems/minimum-number-of-work-sessions-to-finish-the-tasks/) |
| 每个点都走一遍 | 多带一维「最后一个」：`dp[mask][last]` | [847](https://leetcode.com/problems/shortest-path-visiting-all-nodes/) |

### 树形 DP {#tree}

**状态**：`dp[v]` = v 这棵子树　**转移**：由左右孩子的返回值推出来　**顺序**：后序，孩子先算完

**判据**：下标是树上的节点　**细讲**：[递归](./recursion) §1（先写契约）、[DFS](./dfs)

| 问法 | 解法 | 例题 |
|---|---|---|
| 每个点返回几种状态 | 968 返回 NEED / CAM / COVERED，根最后单独收尾；337 返回 (偷, 不偷) | [968](https://leetcode.com/problems/binary-tree-cameras/) · [337](https://leetcode.com/problems/house-robber-iii/) |
| 经过当前点的最长链 | 只往上交单边最长，在当前点拼左 + 右顺手更新全局答案 | [124](https://leetcode.com/problems/binary-tree-maximum-path-sum/) · [543](https://leetcode.com/problems/diameter-of-binary-tree/) |

### 组合计数 {#count}

**状态**：`dp[n][k]` = 方案数 mod p　**转移**：看最后一个 / 最小的那个放在哪　**顺序**：n 从小到大

**判据**：要求答案取模，下标是 (n, k) 这种计数参数　**细讲**：[组合计数](../advanced/combinatorics)

| 问法 | 解法 | 例题 |
|---|---|---|
| 杨辉三角 / 组合数 | `C(n, k) = C(n−1, k) + C(n−1, k−1)`：这一个选不选 | [118](https://leetcode.com/problems/pascals-triangle/) |
| 从左边看得见 k 根 | 最矮的那根放最左才看得见：`f(n−1, k−1) + (n−1)·f(n−1, k)` | [1866](https://leetcode.com/problems/number-of-ways-to-rearrange-sticks-with-k-sticks-visible/) |
| 左右分开数，再拼起来 | `C(L+R, L) · 左 · 右`，递归下去，最后减掉原数组自己 | [1569](https://leetcode.com/problems/number-of-ways-to-reorder-array-to-get-same-bst/) |

### 倍增 {#doubling}

**状态**：`f[j][v]` = 从 v 跳 2ʲ 步　**转移**：两次 2ʲ⁻¹ 拼成一次 2ʲ　**顺序**：j 从小到大

**判据**：每个点只有一个后继，k 大到 10¹⁰　**细讲**：[图的形状](../advanced/graph-shapes#func)、[快速幂](../advanced/modular)

| 问法 | 解法 | 例题 |
|---|---|---|
| 走 k 步之后在哪、得多少分 | k 按二进制拆，每个 1 位跳一次；更新得分要用旧的 `to` | [2836](https://leetcode.com/problems/maximize-value-of-function-in-a-ball-passing-game/) |
| 第 k 个祖先 | `up[j][v] = up[j−1][up[j−1][v]]` | [1483](https://leetcode.com/problems/kth-ancestor-of-a-tree-node/) |

## 一条统一规律：依赖方向决定一切

小图里箭头从哪来，就决定了表怎么填、能压成什么。规则只有一条：**被依赖的格子必须先算完**（[二维 DP](./2d-dp) §2）。

| 形状 | 依赖 | 填表顺序 | 能滚成 | 题 |
|---|---|---|---|---|
| 线性递推 | 前 1–2 格 | 正序 | 两个标量 | 70 · 198 |
| 以 i 结尾 | 前面所有 j | 正序 | 只看 i-1 时能滚成标量（Kadane），看所有 j 时滚不掉 | 53 · 300 |
| 划分 / 背包 | 前面一个窗口，或跳 w 格 | 正序；0/1 背包容量倒序 | 一维数组，滚不成标量 | 1043 · 322 · 416 |
| 网格 / 两个前缀 | 左、上、左上 | 行优先正序 | 一行 | 62 · 1143 |
| 区间 | 左下 | i 倒序，或按长度递增 | 一般不压 | 5 · 647 |
| 轮廓线 / 状压 | 上一列 / 更小的 mask | 列正序 / mask 正序 | 只留两列 | 1931 |
| 树形 | 孩子 | 后序 | 不用开表，返回值就是状态 | 968 · 124 |

## 栽过的坑

只收自己真栽过的。
