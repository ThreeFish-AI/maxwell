"""列出仓库里测试名带「清单 N」的用例：listed.py <测试文件> → 类.用例，一行一个。跳过整套那 28 条。"""
import ast, sys
for c in ast.parse(open(sys.argv[1], encoding="utf-8").read()).body:
    if isinstance(c, ast.ClassDef):
        for n in c.body:
            if isinstance(n, ast.FunctionDef) and n.name.startswith("test_") and ("清单" in n.name or "法器的命令" in n.name) and not n.name.startswith("test_清单4"): print(f"{c.name}.{n.name}")
