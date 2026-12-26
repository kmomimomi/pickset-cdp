#!/usr/bin/env bash
# ja-check: Claude が書く日本語と「前提」表を、別モデル(Haiku)にレビューさせるための共通処理。
# 参考: https://zenn.dev/ncdc/articles/6ea029ba5ecf65
#
# 判定対象は「ターン開始時のスナップショットとの差分」である。
# Edit / Write だけでなく Bash(heredoc, sed, python) による書き込みも拾う。

JA_CHECK_STATE_DIR="${TMPDIR:-/tmp}/claude-ja-check"
mkdir -p "$JA_CHECK_STATE_DIR" 2>/dev/null

JA_CHECK_MAX_RETRIES=3
JA_CHECK_MODEL="claude-haiku-4-5-20251001"
JA_CHECK_TIMEOUT=30
JA_CHECK_PREMISE_TIMEOUT=45

# 保証の強度に書いてよい 4 値（.claude/rules/premises.md）
JA_CHECK_STRENGTHS=("検査で保証される" "検証しないと明記されている" "未検査" "静的検査は不可能")

JA_JUDGE_PRINCIPLE='以下のテキストに含まれる日本語の地の文が、次のいずれかに当てはまり読みにくいかどうかを判定してください。
1. 英語からの直訳調で不自然（語彙・構文が英語的）
2. 文構造が複雑で、一度読んだだけでは意味が取れない
3. 抽象的に書きすぎている
    ```
    抽象（上段）: 「外部からの情報」      ← 読者: 何のこと？
    具体（下段）: 「Slackでフィードバックをもらう、メールで指摘が来る」 ← わかる
    ```
4. 同じ語が 2 つの意味で使われている
    例: 「落とす」をタイトルでは「追加する」、本文では「検査で弾く」の意味で使う
    例: 「関係」を semantic model の宣言と、一般的な関連性の両方に使う
5. 本文中の番号・参照が、同じ文書内の表や見出しと食い違っている
    例: 「パターン 2 と 3 で差が出る」と書きながら、直後の説明がパターン 1 と 2 になっている
    例: 「案 A を推奨」と書きながら、表に案 A が無い

判定の対象は自然文（説明・要約・コメントなど）のみとし、次は判定対象から除外してください。
- コードブロックや識別子（変数名・関数名など）
- URL・ファイルパス
- 開発現場で定着している専門用語
- 他者の発言や文献からの引用部分

観点 4 と 5 については、差分の外にある文脈が分からない場合は指摘しないでください。
差分の中だけで食い違いが確認できるものに限ってください。

問題がなければ「OK」とだけ出力してください。
問題がある場合は「NG: <具体的な理由>」の形式で、一行で出力してください。
自分の判断に自信が持てない場合は、素通しにせず問題点を指摘してください。

判定対象のテキスト:
---
%s
---'

JA_PREMISE_PRINCIPLE='「前提」表の各行について、「主張」列の内容が「出典」列の示す箇所に実際に書かれているかを判定してください。
判定の規律は .claude/rules/premises.md にあります。検査で保証された不変条件と、文書に書かれただけの約束を混ぜないための表です。

NG にする条件は次の 2 つです。
1. 主張が出典の記述の範囲を超えている（出典に書かれていないことを、書かれているかのように述べている）
2. 出典に該当する記述がまったく無い

次は NG にしないでください。
- 出典が「─」「どの文書にも書かれていない」「本セッションでの導出」など、出典が無いことを明示している行
- 出典が他のチケットの Resolution を指していて、その本文が与えられていない行
- 表現の差にとどまるもの（言い換えの範囲）

問題がなければ「OK」とだけ出力してください。
問題がある場合は「NG: <主張> は <出典> に書かれていない（<何が超えているか>）」の形式で、一行で出力してください。

判定対象の「前提」表:
---
%s
---

出典として挙げられた文書の内容:
---
%s
---'

ja_check_session_id() {
  local sid="$1"
  if [ -z "$sid" ]; then
    sid="default"
  fi
  echo "$sid"
}

# ターン開始時のファイル内容を置くディレクトリ
ja_check_snap_dir() {
  echo "${JA_CHECK_STATE_DIR}/$(ja_check_session_id "$1").snap"
}

# 第 2 引数はカウンタの種類（judge / premise）。フックごとに独立させる。
ja_check_retry_file() {
  echo "${JA_CHECK_STATE_DIR}/$(ja_check_session_id "$1").${2:-judge}.retries"
}

ja_check_get_retry_count() {
  local retry_file
  retry_file="$(ja_check_retry_file "$1" "${2:-judge}")"
  if [ -f "$retry_file" ]; then
    cat "$retry_file"
  else
    echo 0
  fi
}

ja_check_increment_retry() {
  local retry_file count
  retry_file="$(ja_check_retry_file "$1" "${2:-judge}")"
  count=$(ja_check_get_retry_count "$1" "${2:-judge}")
  count=$((count + 1))
  echo "$count" > "$retry_file"
  echo "$count"
}

ja_check_reset_retry() {
  rm -f "$(ja_check_retry_file "$1" "${2:-judge}")"
}

# 使い方: ja_check_json_field '.session_id' <<< "$json"
ja_check_json_field() {
  jq -r "$1 // empty" 2>/dev/null
}

# 判定対象にする Markdown を列挙する。追跡・未追跡の両方を拾う。
ja_check_list_md() {
  git ls-files -com --exclude-standard -- '*.md' 2>/dev/null | sort -u
}

# 判定不能(タイムアウト・呼び出し失敗)時は fail open（＝OK扱い）にする。
# 戻り値: 0=OK(fail open含む) / 1=NG。NG の場合は理由を stdout に出力する。
ja_check_run_judge() {
  local prompt="$1"
  local timeout="${2:-$JA_CHECK_TIMEOUT}"
  local out_file pid waited status result

  # 既に判定用の呼び出し内である場合は再帰しない(fail open)。
  if [ "${JA_CHECK_ACTIVE:-0}" = "1" ]; then
    return 0
  fi

  out_file=$(mktemp "${JA_CHECK_STATE_DIR}/judge.XXXXXX" 2>/dev/null) || return 0

  (
    JA_CHECK_ACTIVE=1 claude -p --safe-mode --model "$JA_CHECK_MODEL" -- "$prompt" \
      > "$out_file" 2>/dev/null < /dev/null
  ) &
  pid=$!

  waited=0
  while kill -0 "$pid" 2>/dev/null; do
    if [ "$waited" -ge "$timeout" ]; then
      kill -9 "$pid" 2>/dev/null
      wait "$pid" 2>/dev/null
      rm -f "$out_file"
      return 0 # timeout -> fail open
    fi
    sleep 1
    waited=$((waited + 1))
  done
  wait "$pid"
  status=$?

  result=$(cat "$out_file" 2>/dev/null)
  rm -f "$out_file"

  if [ "$status" -ne 0 ] || [ -z "$result" ]; then
    return 0 # 呼び出し失敗 -> fail open
  fi

  if printf '%s' "$result" | grep -q '^NG'; then
    printf '%s\n' "$result"
    return 1
  fi

  return 0
}

ja_check_judge_text() {
  local text="$1"
  if [ -z "$(printf '%s' "$text" | tr -d '[:space:]')" ]; then
    return 0
  fi
  ja_check_run_judge "$(printf "$JA_JUDGE_PRINCIPLE" "$text")" "$JA_CHECK_TIMEOUT"
}

# decision:block の JSON を出して終了する。
ja_check_block() {
  local escaped_reason
  escaped_reason="$(printf '%s' "$1" | jq -Rs .)"
  cat <<EOF
{
  "decision": "block",
  "reason": ${escaped_reason}
}
EOF
  exit 0
}
