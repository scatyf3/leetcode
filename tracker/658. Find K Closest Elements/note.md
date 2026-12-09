# 658. Find K Closest Elements

核心的不变量是l/r是候选

> 更准确地说：l、r 都在窗口**外面**，窗口是开区间 (l, r) → 切片 `arr[l+1:r]`，长度 `r - l - 1`，`arr[l]` / `arr[r]` 就是下一步的两个候选。

同一个不变量的题：

| 题 | 哪里是开区间 | 收尾 |
|---|---|---|
| [5 Longest Palindromic Substring](../5.%20Longest%20Palindromic%20Substring/note.md) | 中心扩展停在 `s[l] != s[r]`，l、r 都在回文外面 | `s[l+1:r]` |
| [84 Largest Rectangle in Histogram](../84.%20Largest%20Rectangle%20in%20Histogram/note.md) | left / right 是两侧第一个更矮的柱子，不在矩形里；没有就取 -1 / n | `width = right - left - 1` |
