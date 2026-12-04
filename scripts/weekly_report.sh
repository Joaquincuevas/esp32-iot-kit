#!/usr/bin/env bash
# Weekly health report for the maintainer's three repos (see docs/MAINTAINING.md).
# Needs: gh (logged in with push access, for the traffic API) and jq.
# Usage: scripts/weekly_report.sh [owner] [repo ...]
set -euo pipefail
owner="${1:-Joaquincuevas}"; shift || true
repos=("$@"); [[ ${#repos[@]} -gt 0 ]] || repos=(ridgehop clarent esp32-iot-kit)
since=$(date -u -v-7d +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -u -d '7 days ago' +%Y-%m-%dT%H:%M:%SZ)

printf '%-15s %6s %6s %8s %8s %8s %9s %9s %8s\n' repo stars forks contrib ext_open ext_7d_cl unanswrd views_14d uniq_14d
for repo in "${repos[@]}"; do
  r="$owner/$repo"
  read -r stars forks < <(gh api "repos/$r" -q '"\(.stargazers_count) \(.forks_count)"')
  contrib=$(gh api "repos/$r/contributors?per_page=100&anon=1" --paginate -q '.[] | select(.type != "Bot") | .login // .email' | wc -l | tr -d ' ')
  # External = PRs whose author is not the owner and not a bot.
  ext_open=$(gh pr list -R "$r" --state open --limit 200 --json author \
    -q "[.[] | select(.author.login != \"$owner\" and (.author.is_bot | not))] | length")
  ext_closed=$(gh pr list -R "$r" --state closed --limit 200 --json author,closedAt \
    -q "[.[] | select(.author.login != \"$owner\" and (.author.is_bot | not) and .closedAt >= \"$since\")] | length")
  # Unanswered = open issues/PRs from others with no comment yet.
  unanswered=$(gh issue list -R "$r" --state open --limit 200 --json author,comments \
    -q "[.[] | select(.author.login != \"$owner\" and (.comments | length) == 0)] | length")
  read -r views uniques < <(gh api "repos/$r/traffic/views" -q '"\(.count) \(.uniques)"' 2>/dev/null || echo "- -")
  printf '%-15s %6s %6s %8s %8s %8s %9s %9s %8s\n' "$repo" "$stars" "$forks" "$contrib" "$ext_open" "$ext_closed" \
    "$unanswered" "$views" "$uniques"
done
echo
echo "Top referrers (14 days):"
for repo in "${repos[@]}"; do
  gh api "repos/$owner/$repo/traffic/popular/referrers" -q ".[:3][] | \"  $repo: \(.referrer) (\(.uniques) uniques)\"" 2>/dev/null || true
done
