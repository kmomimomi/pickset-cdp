#!/usr/bin/env bash
# PreToolUse(Bash): gh issue/pr の作成・コメント・編集コマンドを検知し、
# --title/--body 等に含まれる日本語が読みにくくないかを判定してブロックする。
# 参考: https://zenn.dev/ncdc/articles/6ea029ba5ecf65

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=./common.sh
source "${SCRIPT_DIR}/common.sh"

input_json="$(cat)"

command="$(printf '%s' "$input_json" | ja_check_json_field '.tool_input.command')"
session_id="$(printf '%s' "$input_json" | ja_check_json_field '.session_id')"

# gh の issue/pr 作成・コメント・編集以外は対象外。
if ! printf '%s' "$command" | grep -qE '^[^|;&]*\bgh\b.*\b(issue|pr)\b.*\b(create|comment|edit)\b'; then
  exit 0
fi

if [ "${JA_CHECK_ACTIVE:-0}" = "1" ]; then
  exit 0
fi

# --title/-t/--body/-b の値と --body-file/-F が指すファイルの中身を抽出する。
extracted_text="$(
  python3 - "$command" <<'PY'
import shlex
import sys

command = sys.argv[1]
try:
    tokens = shlex.split(command)
except ValueError:
    sys.exit(0)

texts = []
i = 0
while i < len(tokens):
    tok = tokens[i]
    if tok in ("--title", "-t", "--body", "-b"):
        if i + 1 < len(tokens):
            texts.append(tokens[i + 1])
            i += 1
    elif tok in ("--body-file", "-F"):
        if i + 1 < len(tokens):
            path = tokens[i + 1]
            if path != "-":
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        texts.append(f.read())
                except OSError:
                    pass
            i += 1
    i += 1

print("\n\n".join(texts))
PY
)"

if [ -z "$(printf '%s' "$extracted_text" | tr -d '[:space:]')" ]; then
  exit 0
fi

retry_count=$(ja_check_get_retry_count "$session_id")
if [ "$retry_count" -ge "$JA_CHECK_MAX_RETRIES" ]; then
  # 差し戻し上限に達した場合は fail open(無限ループ防止)。
  ja_check_reset_retry "$session_id"
  exit 0
fi

if reason="$(ja_check_judge_text "$extracted_text")"; then
  exit 0
fi

ja_check_increment_retry "$session_id" >/dev/null

escaped_reason="$(printf '%s' "$reason" | jq -Rs .)"
cat <<EOF
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": ${escaped_reason}
  }
}
EOF
exit 0
