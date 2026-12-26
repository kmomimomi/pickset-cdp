---
id: TASK-6
title: R4 セグメントの部品参照とパラメータ化の先行事例を調べる
status: Done
assignee: []
created_date: '2026-12-26T18:16:13Z'
updated_date: '2026-12-26T18:42:22Z'
field_updated_at:
  labels: '2026-12-26T18:39:12.517Z'
  content: '2026-12-26T18:42:22.452Z'
labels:
  - wayfinder:research`（AFK）
milestone: m-1
dependencies: []
references:
  - 仕様書
documentation:
  - docs/wayfinder/research/R4-segment-reuse.md
decisions:
  - decision-165
ordinal: 6000
workflow_history:
  - at: '2026-12-26T18:16:14Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
- 成果物: `docs/wayfinder/research/R4-segment-reuse.md`

### Question

セグメント（Audience）の定義から、別のセグメントを部品として参照する仕組みと、値だけを替えて複製する仕組みを、先行製品はどう持っているか。T39 と T40 の判断材料にする。

### 調べること

| 観点 | 内容 |
| --- | --- |
| 参照の形 | 別のセグメントを名前で参照するか、定義を展開して埋め込むか |
| 参照の向き | 含める（＋）と除外する（－）の両方を持つか |
| 循環と入れ子の段数 | 循環参照の検出、入れ子の段数の上限 |
| population の違い | 参照元と参照先で population（親モデル）が違うときの扱い |
| 変更の伝わり方 | 部品を変えたとき、参照する側に変更がどう伝わるか。版の固定はあるか |
| SQL の形 | 参照先を CTE にするか、インライン展開するか、実体化したテーブルを読むか |
| パラメータ | 日数・コード・日付などを引数として渡せるか。渡せる値の型 |
| 部品の置き場所 | 部品と出力する完成形を区別するか |

対象の候補は Hightouch（Audience の中の Audience 参照、Audience テンプレート）、Braze、Segment（Twilio Engage）、Amplitude、dbt の macro と ref、Looker の filter と templated filter、MetricFlow の saved query である。一次情報（公式ドキュメント、仕様書）だけを根拠にする。推測は「推測」と明記する。

### 背景

一般的なユースケースでは、別のセグメントを条件に使う（部品として参照する）ことが多い。含める参照と除外する参照があり、入れ子は何段かになる。部品の多くは、配信禁止の顧客、オプトアウト、年齢、災害地域、既配信を外す条件である。

値だけを替える複製も多い。1 つのテンプレートを複製して、日数とコードだけを入れる。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 部品の参照が多く、入れ子が何段かになる | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| pickset のセグメント仕様には、別のセグメントを参照する手段が無い | `segment-spec.md` Set Expressions の Schema（`kind` は `intersect` / `union` / `except` / `attribute_subsegment` / `aggregate_subsegment` の 5 つ） | 検査で保証される。5 つ以外の `kind` は検査 2 で落ちる（`src/pickset/segment_spec_parser.py`） |

---
元ファイル: `docs/wayfinder/tickets/R4-prior-art-segment-reuse.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 別のセグメントを名前で参照するか、定義を展開して埋め込むかを調べる
- [x] #2 参照が「含める」と「除外する」の両方を持つかを調べる
- [x] #3 循環参照の検出と、入れ子の段数の上限を調べる
- [x] #4 参照元と参照先で population が違うときの扱いを調べる
- [x] #5 部品の変更が参照する側にどう伝わるかと、版の固定の有無を調べる
- [x] #6 参照先の SQL の形（CTE、インライン展開、実体化テーブル）を調べる
- [x] #7 日数・コード・日付などの引数を渡せるかと、値の型を調べる
- [x] #8 部品と出力する完成形を区別するかを調べる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

- CDP 系の 4 製品（Hightouch、Braze、Twilio Engage、Amplitude）は、別のセグメントを名前で参照できる。含める・除外するの両方を持つ。
- 定義の展開は、参照ではなく複製（テンプレート）の手段として別にある。
- Braze は入れ子を 1 段に限る。この制限は部品を何段も重ねる使い方と合わない。
- 版を固定できるのは dbt の `ref(..., v=)` だけである。
- CDP 系に型付きの引数は無い。型で値を制限できるのは Looker の `parameter` だけである。
- 詳細は `docs/wayfinder/research/R4-segment-reuse.md` にある。

### Resolution

調査結果は `docs/wayfinder/research/R4-segment-reuse.md` にある。

- **部品参照。** CDP 系の 4 製品（Hightouch、Braze、Twilio Engage、Amplitude）は、どれも別のセグメントを名前で参照できる。含める・除外するの両方を持つ。定義を展開して埋め込む方式は、参照ではなく複製（テンプレート）の手段として別に用意されている。
- **循環と入れ子の段数。** Engage は編集時に循環をエラーにする。Braze は入れ子を 1 段に限る。dbt は `Found a cycle` で止まる。1 段の制限は、部品を何段も重ねる使い方と合わない。
- **population の違い。** 明文があるのは Engage だけ（account 単位と user 単位）。Hightouch の参照も同じ population を必須にすると推測する。
- **変更の伝わり方。** 版を固定できるのは dbt の `ref(..., v=)` だけ。CDP 系は版の固定の代わりに、依存一覧と削除時の保護を持つ。
- **SQL の形。** dbt の ephemeral は CTE で展開する。pickset に最も近いのはこの形と推測する。
- **パラメータ。** CDP 系に型付きの引数は無い。Hightouch の Audience テンプレートは空欄を埋めて複製し、作成後は独立する。型で値を制限できるのは Looker の `parameter` だけである。

Braze と Amplitude の引用は、取得ツールの制限で長い文の一部を切り出している。仕様の根拠に使う前に、原文で確かめる。
<!-- SECTION:FINAL_SUMMARY:END -->
