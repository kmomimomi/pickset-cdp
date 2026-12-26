#!/usr/bin/env bash
# UserPromptSubmit: ターン開始時の Markdown を丸ごと退避する。
# Stop フックはこの退避分との差分だけを判定するので、
# Edit / Write を使わず Bash で書き換えた場合も取りこぼさない。

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=./common.sh
source "${SCRIPT_DIR}/common.sh"

input_json="$(cat)"
session_id="$(printf '%s' "$input_json" | ja_check_json_field '.session_id')"

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

snap_dir="$(ja_check_snap_dir "$session_id")"
rm -rf "$snap_dir"
mkdir -p "$snap_dir" 2>/dev/null || exit 0

ja_check_list_md | while IFS= read -r f; do
  [ -f "$f" ] || continue
  dest="${snap_dir}/${f}"
  mkdir -p "$(dirname "$dest")" 2>/dev/null
  cp "$f" "$dest" 2>/dev/null
done

# 差し戻しカウンタはターンごとにリセットする。
ja_check_reset_retry "$session_id" judge
ja_check_reset_retry "$session_id" premise

exit 0
