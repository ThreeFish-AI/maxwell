#!/bin/bash
# 关在笼子里重跑一题：go.sh 题名 q1.txt|q2.txt [--base | --home 冻结副本]。题面指向 /private/tmp/material-pQYm3z，不在就先从 material/ 拷回去。
K=$(cd "$(dirname "$0")" && pwd); name=$1; q="$K/$2"; shift 2
side=skill; [ "$1" = --base ] && side=base
[ -d /private/tmp/material-pQYm3z ] || cp -Rp "$K/material" /private/tmp/material-pQYm3z
B=$(mktemp -d); printf '#!/bin/bash\nexec /usr/bin/sandbox-exec -f "%s" "%s" "$@"\n' "$K/$side.sb" "$(command -v claude)" > "$B/claude"; chmod +x "$B/claude"
cd "$K/../../../.." && PATH="$B:$PATH" exec python3 skills/_evals/run_task.py "$name" --say "$(cat "$q")" --usd 15 --timeout 3600 "$@"
