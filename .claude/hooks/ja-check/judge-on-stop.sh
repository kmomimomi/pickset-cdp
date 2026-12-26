#!/usr/bin/env bash
# Stop: ターン開始時のスナップショットと現在の Markdown を突き合わせ、
# 増えた行だけを読みやすさの観点で判定する。
# NG の場合は decision:block で差し戻す(最大 JA_CHECK_MAX_RETRIES 回)。

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=./common.sh
source "${SCRIPT_DIR}/common.sh"

input_json="$(cat)"
session_id="$(printf '%s' "$input_json" | ja_check_json_field '.session_id')"

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

snap_dir="$(ja_check_snap_dir "$session_id")"
[ -d "$snap_dir" ] || exit 0

# 変更・新規のファイルについて、増えた行だけを集める。
diff_text="$(
  ja_check_list_md | while IFS= read -r f; do
    [ -f "$f" ] || continue
    old="${snap_dir}/${f}"
    if [ -f "$old" ]; then
      cmp -s "$old" "$f" && continue
      body="$(diff "$old" "$f" | grep '^>' | sed 's/^> //')"
    else
      body="$(cat "$f")"
    fi
    [ -z "$(printf '%s' "$body" | tr -d '[:space:]')" ] && continue
    printf -- '--- file: %s ---\n%s\n\n' "$f" "$body"
  done
)"

# 日本語を含まないなら判定しない。
if ! printf '%s' "$diff_text" | python3 -c '
import re, sys
sys.exit(0 if re.search(r"[぀-ヿ一-鿿]", sys.stdin.read()) else 1)
'; then
  exit 0
fi

retry_count=$(ja_check_get_retry_count "$session_id" judge)
if [ "$retry_count" -ge "$JA_CHECK_MAX_RETRIES" ]; then
  # 差し戻し上限に達した場合は fail open(無限ループ防止)。
  exit 0
fi

if reason="$(ja_check_judge_text "$diff_text")"; then
  ja_check_reset_retry "$session_id" judge
  exit 0
fi

ja_check_increment_retry "$session_id" judge >/dev/null
ja_check_block "$reason"
