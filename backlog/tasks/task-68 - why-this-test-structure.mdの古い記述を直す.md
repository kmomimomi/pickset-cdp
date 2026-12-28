---
id: TASK-68
title: why-this-test-structure.mdの古い記述を直す
status: Done
assignee:
  - '@職人-68'
created_date: '2026-12-28T03:36:22Z'
updated_date: '2026-12-28T07:46:19Z'
field_updated_at:
  status: '2026-12-28T07:45:56.922Z'
  assignee: '2026-12-28T07:13:08.723Z'
  content: '2026-12-28T07:46:19.653Z'
labels: []
dependencies: []
modified_files:
  - docs/architecture/why-this-test-structure.md
ordinal: 68000
workflow_history:
  - at: '2026-12-28T03:36:23Z'
    status: To Do
  - at: '2026-12-28T06:22:26Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:13:08Z'
    from: 対応待ち
    status: In Progress
  - at: '2026-12-28T07:18:28Z'
    checked: {ac: [1, 2, 3, 4], dod: [1, 2, 3, 4, 5]}
  - at: '2026-12-28T07:22:26Z'
    checked: {dod: [6]}
  - at: '2026-12-28T07:22:26Z'
    from: In Progress
    status: 受入待ち
  - at: '2026-12-28T07:41:26Z'
    checked: {dod: [7]}
  - at: '2026-12-28T07:45:56Z'
    from: 受入待ち
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
「CI は置かない」などの記述が現状と合わない。TASK-67の対象外だった。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 現状と一致している
- [x] #2 why-this-test-structure.md の CI の記述が .github/workflows の内容と一致する
- [x] #3 テストの構成と件数の記述が tests/ の実際の内容と一致し、test-structure.md と矛盾しない
- [x] #4 直した箇所と根拠を Final Summary に一覧で書く
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 受け入れ条件をすべて確認した
- [x] #2 uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
- [x] #3 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
- [x] #4 Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
- [x] #5 未回答の質問が無い
- [x] #6 残った問題を新しいチケットにした
- [x] #7 工場長が受入試験のケースを消化し、受入OKにした
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. .github/workflows/ci.yml、tests/、test-structure.md を読み、pytest で件数を数える
2. why-this-test-structure.md の記述を1つずつ照合する。今の動きの記述は実行して確かめる
3. why-this-test-structure.md だけを直す。docs/spec/ は変えず、食い違いは報告する
4. ゲートを流し、Final Summary に直した箇所と根拠を書く
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: なし。

受入試験ケース
1. .github/workflows と why-this-test-structure.md の CI の記述を比べる。期待: 一致する。
2. tests/ の構成と件数を記述と比べる。期待: 一致し、test-structure.md と矛盾しない。
3. Final Summary を読む。期待: 直した箇所と根拠の一覧と、「現状と一致している」の説明がある。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:59:28Z

---

この受け入れ条件の通りではあるんですけど、ただ、この「現状と一致している」が何を指すのかは、発注者に対して説明してくださいね。

---

author: @班長
created: 2026-12-28T07:12:58Z

---

発注者が 2026-12-28 の Comment で受け入れ条件を承認した。「現状と一致している」が何を指すかを発注者に説明する。説明: CI の記述が .github/workflows の内容と同じで、テストの構成と件数の記述が tests/ の中身と同じであること。

---

author: @班長
created: 2026-12-28T07:35:13Z

---

受入試験の実施結果
実施日: 2026-12-28。実施者: @班長。判定欄は班長の確認結果で、受入の判定は工場長が行う。

受入試験ケース
1. 合格: ci.yml と記述は一致する (push と pull_request、4コマンド、ubuntu-latest、Python 3.12、uv sync --locked)。
2. 不合格: 件数は tests/ と一致する (482件、golden 42件、semantic model の Negative 31件、エスケープハッチ6件)。しかし test-structure.md と次の3点が矛盾する。
 - 形の崩れた semantic model: test-structure.md は「Python の例外がそのまま出る」。本書とコードは検査14で落ちる。
 - UPDATE と DELETE: test-structure.md は「検査12を通る」。本書とコードは、通るのは集約関数を含む文だけ。
 - 検査番号: test-structure.md は semantic model の検査を1〜13とする。本書とコードには検査14がある。
 直すのは test-structure.md の側で、TASK-73 (対応待ち) の範囲。ケースを件数と構成だけの比較と読むなら合格になる。
3. 合格: 直した箇所と根拠の一覧、「現状と一致している」の説明がある。

受け入れ条件
- #1 合格: 説明されている範囲 (CI、テストの構成と件数) と、決めていないことの今の動きはコードと一致する。
- #2 合格。
- #3 不合格 (ケース2と同じ理由)。チェックは付いたままにした。
- #4 合格。

Definition of Done
- #1 未達: 受け入れ条件 #3 による。
- #2 合格。
- #3 合格: 決定なしと書かれている。
- #4 合格: ただし「未チケット」の記述は古い。残課題は main の TASK-73 と TASK-74 に起票済み。
- #5 合格: このチケットに未回答の質問は無い。
- #6 合格: ただし「空けたままにするセル」の2行は TASK-73 の本文に無い。
- #7 工場長の判定待ち。

差分: docs/architecture/why-this-test-structure.md (古い記述の修正) と、このチケット。
ゲート: 作業ブランチに main (41ab6eb) を取り込んだ使い捨てのコピーで実施した。pytest 482件成功、ruff check、lint-imports (9 kept)、ty check、backlog doctor も成功。
CI: 5ddc02c は success。このコメントより後のコミットは別に報告する。

---

author: @班長
created: 2026-12-28T07:41:26Z

---

工場長の受入判定 (2026-12-28): 受入OK。
理由: ケース2の不合格は test-structure.md 側の矛盾である。TASK-68 の修正範囲 (why-this-test-structure.md) はコードと合っている。矛盾の修正は TASK-73 の範囲として残す。
受け入れ条件 #3 の「test-structure.md と矛盾しない」は、この判定により TASK-73 に残して受け入れる。

---
<!-- COMMENTS:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
why-this-test-structure.md の古い記述を直した。直したのはこの文書とこのチケットだけで、docs/spec/ は変えていない。

## 発注者向け: 「現状と一致している」が指すもの
文書の記述が、2026-12-28 の task/68-why-test-doc ブランチの中身と同じであること。比べた組は次のとおり。

| 文書の記述 | 比べた相手 |
| --- | --- |
| CI の有無、実行する内容 | .github/workflows/ci.yml(ワークフローはこの1本) |
| テストの件数、呼ぶ関数、比べ方 | tests/ と pytest の収集結果(482件) |
| 件数と合格の条件 | test-structure.md(この2つに矛盾なし) |
| 「決めていないこと」の今の動き | コードを実行した結果、tests/、docs/spec/ |

次の3つは含まない。
- GitHub 上の CI の実行結果は見ていない。
- 過去の実測(T15、T19 の手作業の確かめ)はやり直していない。
- 設計の理由が今も妥当かは見直していない。

## 直した箇所と根拠
| 直した箇所 | 根拠 |
| --- | --- |
| CI を置かない → GitHub Actions に置く(一覧表と本文) | ci.yml。追加はコミット 0af2ad1 |
| 3つのコマンド → 4つ | ci.yml、test-structure.md「合格の条件」 |
| 全件約5秒、リモートが無いという記述を削除 | git remote -v に origin がある。今回の pytest は16〜21秒 |
| DuckDB は固定していない → CI には uv.lock の版が入る | ci.yml の uv sync --locked |
| golden 40件 → 42件 | tests/golden/ の入力42件 |
| semantic model の Negative 26件 → 31件 | test_semantic_model_parser.py の CASES |
| 実行のテストに、エスケープハッチ6件と、行を比べる他のテストを追記 | test_duckdb.py、test_same_set.py、test_guide_examples.py |
| build_semantic_model を呼ぶ → ReachGraph を作る | test_reach_graph.py |
| 検査番号は仕様が定める → 仮の番号の検査14という例外を追記 | semantic_model/model.py のコメント、semantic-model.md の Validation |
| 決めていないこと 4件 → 2件 | 実行結果。not は sql-generation.md「EXISTS境界」、having の field は segment-spec.md の検査9で決まっている |
| 形の崩れた semantic model は Python の例外 → 検査14 | 実行結果と N32key・N32type・N32on |
| UPDATE と DELETE は検査12を通る → 集約関数を含む文は通る | 実行結果(通ることは DELETE で確認) |
| resolver.py のパスを src/pickset/compile/ に修正 | 実ファイル |
| af1c6e9 は今の履歴に無いと追記 | git cat-file |
| 前提の表の CI・リモート・体制・日付の行を更新 | 上記のファイル、SKILL.md「体制」 |
| 見直す条件に当たった2件(依存の向き、網羅)を「未見直し」と追記 | CI がある。担当が複数いる |
| CI を置くかの「見直す条件」を「決めていない」に変更 | 元の条件は CI を置く条件だった。置いた後の条件は記録が無い |

決定はしていない。CI の利点と代償の表は今回書いた説明である。CI を置いた理由の記録は、backlog/ と docs/wayfinder/ の検索とコミットメッセージでは見つからなかった。

## 実行した確認と結果
uv run pytest(482 passed)、uv run ruff check、uv run lint-imports(9 kept)、uv run ty check、backlog doctor がすべて成功。
このセッションは作業場所へ cd できないので、uv --directory、git -C、BACKLOG_CWD で対象を指定した。

## 申し送り(起票済み)
1. test-structure.md の「確かめていないこと」が古い(形の崩れた semantic model、UPDATE/DELETE)。検査を1〜13とする記述と「CASES にだけある」の一覧にも漏れがある(検査14、N9hvr、N31op、N32*)。→ TASK-73
2. test-cases.md に N9hv、N9hvr、semantic model の N31op と N32* が無い。「5. 空けたままにするセル」の2行が古い。→ TASK-73 (2行の件はコメント)
3. 検査14を docs/spec/semantic-model.md に載せるかは発注者の判断が要る。→ TASK-74
4. 集約関数を含む DELETE 文のメトリック式が検査12を通る。→ TASK-74
5. 依存の向きと網羅の測り方を見直すかは未判断。→ TASK-73

## 受入とマージ
工場長が 2026-12-28 に受入OKとした。受入試験ケース2と受け入れ条件 #3 の test-structure.md との矛盾は、TASK-73 に残す。main へのマージは 2b9f72a、CI は success。
<!-- SECTION:FINAL_SUMMARY:END -->
