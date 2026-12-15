#!/bin/sh
# 生成知乎轮次数据并提交；有 GitHub 凭据时自动推送。
# 用法：scripts/publish_zhihu.sh [--industries pulati,yujia] [--recent-days 14]
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO"

python3 scripts/zhihu_mining.py --recent-days 14 "$@"

git add -A data/zhihu scripts/zhihu_mining.py docs/schema.md 2>/dev/null || true
if git diff --cached --quiet; then
  echo "no changes"
else
  git commit -q -m "zhihu: $(date -u +%Y-%m-%d_%H%M%S)" || true
fi

# 推送失败不阻塞本地数据落盘（缺凭据时只提交到本地）
if git remote get-url origin >/dev/null 2>&1; then
  git pull -q --rebase --autostash >/dev/null 2>&1 || true
  if GIT_TERMINAL_PROMPT=0 git push -q 2>/tmp/zhihu_push.err; then
    echo "pushed $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  else
    echo "commit ok, push skipped: $(head -1 /tmp/zhihu_push.err 2>/dev/null)"
  fi
fi
