#!/bin/sh
# 生成知乎轮次数据并推到 GitHub
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO"

python3 scripts/zhihu_mining.py --recent-days 14 "$@"

git add -A data/zhihu scripts/zhihu_mining.py
if git diff --cached --quiet; then
  echo "no changes"
else
  git commit -q -m "zhihu: $(date -u +%Y-%m-%d_%H%M%S)"
fi
git pull -q --rebase --autostash || true
git push -q && echo "pushed $(date -u +%Y-%m-%dT%H:%M:%SZ)"
