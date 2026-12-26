#!/bin/bash
# frontier = status: open かつ blocked-by の全てが closed かつ未 claim（assignee 行が無い）
# 使い方: bash docs/wayfinder/frontier.sh
cd "$(dirname "$0")"
printf '%-10s %s\n' "状態" "チケット"
for f in tickets/*.md; do
  grep -q '^- status: open' "$f" || continue
  title=$(head -1 "$f" | sed 's/^# //')
  claimed=$(grep -c '^- assignee:' "$f" || true)
  blocked=no
  while IFS= read -r d; do
    [ -z "$d" ] && continue
    grep -q 'status: \*\*closed\*\*' "tickets/$d" || blocked=yes
  done < <(grep -m1 '^- blocked-by' "$f" | grep -o '](\./[A-Za-z0-9-]*\.md)' | sed 's/](\.\///;s/)//' | sort -u)
  if [ "$blocked" = "yes" ]; then
    printf '%-10s %s\n' "blocked" "$title"
  elif [ "$claimed" != "0" ]; then
    printf '%-10s %s\n' "claimed" "$title"
  else
    printf '%-10s %s\n' "FRONTIER" "$title"
  fi
done
