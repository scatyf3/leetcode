# 678. Valid Parenthesis String

1. 回溯的返回条件是idx==len
2. 只需要维护左括号，left==right 无法区分()和)(
3. * 可以左右和空
4. 防止tle =>记忆化搜索=> dfs返回bool，用@cache