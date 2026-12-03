class Solution:
    def countComponents(self, n: int, edges: list[list[int]]) -> int:
        parents = [i for i in range(n)]
        def find(node):
            while parents[node] != node:
                parents[node] = parents[parents[node]]  # 指向爷爷
                node = parents[node]                    # 跳到爷爷
            return node
        # edges.sort()
        for src,dst in edges:
            src_root=find(src)
            dst_root=find(dst)
            if src_root!=dst_root:
                parents[src_root]=dst_root
        # print(parents) => [1, 2, 2, 4, 4]

        # tree detaction
        st = set()
        for parent in parents:
            root=find(parent)
            if root not in st:
                st.add(root)
        # print(st)
        return len(st)

