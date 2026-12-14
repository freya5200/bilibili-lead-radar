#!/bin/sh
# 合并线索并把快照推到 GitHub
set -e
BOT=/home/octo/.octopus/bots/bot
REPO=$BOT/repos/lead-radar

cd "$BOT"
python3 scripts/merge_leads.py >/tmp/merge_leads.out

cd "$REPO"
cp "$BOT/data/merged/leads_merged_latest.json" data/leads_merged_latest.json
cp "$BOT/data/merged/summary.md" data/summary.md
cp "$BOT/data/merged/leads_merged_$(date +%F).json" data/ 2>/dev/null || true

git add -A
if git diff --cached --quiet; then
  echo "no changes"
else
  git commit -q -m "leads: $(date -u +%Y-%m-%d_%H%M%S)"
fi
git pull -q --rebase --autostash || true
git push -q
echo "pushed $(date -u +%Y-%m-%dT%H:%M:%SZ)"
