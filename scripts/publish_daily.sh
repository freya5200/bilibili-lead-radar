#!/bin/sh
# 把 reports/ 下的日报提交并推送到 GitHub（幂等；无变化则跳过 commit）
set -e
REPO=/home/octo/.octopus/bots/bot/repos/lead-radar
D="${1:?usage: publish_daily.sh YYYY-MM-DD}"

cd "$REPO"
git pull -q --rebase --autostash || true
git add reports
if git diff --cached --quiet; then
  echo "no changes"
else
  git commit -q -m "report(daily): $D"
fi
git push -q
echo "pushed $(git rev-parse --short HEAD) $(date -u +%Y-%m-%dT%H:%M:%SZ)"
