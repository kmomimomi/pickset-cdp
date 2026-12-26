#!/usr/bin/env bash
# Stop: 変更された Markdown の「前提」表を検査する。
#   1. 保証の強度が premises.md の 4 値のいずれかか（決定的に判定）
#   2. 主張が出典に実際に書かれているか（出典の本文を渡してモデルに判定させる）

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=./common.sh
source "${SCRIPT_DIR}/common.sh"

input_json="$(cat)"
session_id="$(printf '%s' "$input_json" | ja_check_json_field '.session_id')"

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

snap_dir="$(ja_check_snap_dir "$session_id")"
[ -d "$snap_dir" ] || exit 0

# ターン中に変わった Markdown だけを対象にする。
changed=()
while IFS= read -r f; do
  [ -f "$f" ] || continue
  old="${snap_dir}/${f}"
  if [ -f "$old" ]; then
    cmp -s "$old" "$f" && continue
  fi
  changed+=("$f")
done < <(ja_check_list_md)

[ "${#changed[@]}" -eq 0 ] && exit 0

retry_count=$(ja_check_get_retry_count "$session_id" premise)
if [ "$retry_count" -ge "$JA_CHECK_MAX_RETRIES" ]; then
  exit 0
fi

extracted="$(python3 "${SCRIPT_DIR}/extract-premises.py" "${changed[@]}" 2>/dev/null)"
[ -z "$extracted" ] && exit 0

strength_ng="$(printf '%s' "$extracted" | jq -r '.strength_ng[]?' 2>/dev/null)"
if [ -n "$strength_ng" ]; then
  ja_check_increment_retry "$session_id" premise >/dev/null
  ja_check_block "NG: 保証の強度が premises.md の 4 値になっていない行がある。
${strength_ng}"
fi

table="$(printf '%s' "$extracted" | jq -r '.table // empty' 2>/dev/null)"
sources="$(printf '%s' "$extracted" | jq -r '.sources // empty' 2>/dev/null)"
if [ -z "$table" ] || [ -z "$sources" ]; then
  ja_check_reset_retry "$session_id" premise
  exit 0
fi

prompt="$(printf "$JA_PREMISE_PRINCIPLE" "$table" "$sources")"
if reason="$(ja_check_run_judge "$prompt" "$JA_CHECK_PREMISE_TIMEOUT")"; then
  ja_check_reset_retry "$session_id" premise
  exit 0
fi

ja_check_increment_retry "$session_id" premise >/dev/null
ja_check_block "$reason"
