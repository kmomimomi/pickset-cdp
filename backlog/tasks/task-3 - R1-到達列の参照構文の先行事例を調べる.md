---
id: TASK-3
title: R1 到達列の参照構文の先行事例を調べる
status: Done
assignee: []
created_date: '2026-12-26T18:16:11Z'
updated_date: '2026-12-26T18:41:59Z'
field_updated_at:
  labels: '2026-12-26T18:38:48.587Z'
  content: '2026-12-26T18:41:59.123Z'
labels:
  - wayfinder:research`（AFK）
milestone: m-3
dependencies: []
references:
  - 仕様書
documentation:
  - docs/wayfinder/research/R1-reached-field-syntax.md
decisions:
  - decision-3
ordinal: 3000
workflow_history:
  - at: '2026-12-26T18:16:12Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
- 成果物: `docs/wayfinder/research/R1-reached-field-syntax.md`

### Question

述語から「N:1 の関係で到達した別データセットの列」を参照する構文を、既存のセマンティックレイヤー製品はどう表現しているか調べる。`semantic-model.md` は「構造は Apache Ossie にできるだけ揃えている」と宣言している。Ossie に同等の表現があればそれに従う。無ければ「Ossie に無い拡張」として差分表に 1 行足す。

調べる対象:

- Apache Ossie（`0.2.0.dev0` 以降）── relationships / join と、列参照の記法
- Cube ── `joins` と `{cube.member}` 記法
- dbt Semantic Layer / MetricFlow ── entity path（`entity__dimension` の二重アンダースコア記法）
- Looker ── explore と join、`view_name.field_name`
- Malloy ── join と path 参照
- Hightouch / Segment などの CDP のオーディエンス条件における related property

知りたいこと:

1. 記法（ドット / 二重アンダースコア / path 配列 / 関係名を `via` で名指し）
2. 経路が複数あるときの曖昧性解決（エラーにする / 関係名で明示 / 最短経路）
3. N:1 に限るのか、1:N 方向の到達も許すのか（許すなら集約を要求するのか）
4. semantic model 側に事前宣言（join の許可リスト、explore 相当）が必要かどうか

**注**: この環境に `research` スキルは存在しない。`ToolSearch` で `WebSearch` / `WebFetch` を取得して調べる。`git` は触らない（並行セッションがある）。

---
元ファイル: `docs/wayfinder/tickets/R1-prior-art-reached-field-syntax.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 各製品が到達列をどの記法で参照するかを調べる
- [x] #2 経路が複数あるときの曖昧性の解決方法を調べる
- [x] #3 到達を N:1 に限るか、1:N 方向も許すかを調べる
- [x] #4 semantic model 側に join の事前宣言が必要かを調べる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

Apache Ossie には、述語から到達列を参照する構文が無い。到達列参照は Ossie に無い拡張になる。

- 調査の推奨は、2 部ドット記法（案 1）と経路一意性の検査の組み合わせである。
- 構造化参照（案 2）と経路の明示（案 3）も整理した。案 3 の `via` は将来拡張として予約する。
- 追加の指定なしに 1:N 到達を許す製品は無い。
- `semantic-model.md` の Ossie との差分表に行を足す必要は無い。
- 構文の決定は T2 で行う。

### Resolution

成果物: `docs/wayfinder/research/R1-reached-field-syntax.md`。一次情報（GitHub の spec ファイル、各製品の公式ドキュメント）のみを根拠に、Apache Ossie / Cube / MetricFlow / Looker / Malloy / Hightouch / Segment / Braze の 8 件を調査。

分かったことの要点:

1. **Apache Ossie には述語から到達列を参照する構文が存在しない。** core spec に filter / predicate / segment の概念自体が無い（ROADMAP の将来項目）。クロスデータセット参照は metric の集約式内の `dataset.field` だけである。式言語仕様は識別子を `FieldExpr: Field | Field '.' Field` と**2 部に明示的に限っている**。到達列参照は必然的に Ossie に無い拡張になる。ただし Ossie が縛るのは参照トークンの形だけなので、2 部ドットを選べば「式言語と同形」と言える。
2. **記法は 2 系統に割れる。** 一つは平坦な 2 部参照（Ossie の metric 式、Looker `${view.field}`）で、経路の一意性を前提にする。もう一つは経路を明示する path（Cube views の `join_path`、Malloy の `a.b.c`、MetricFlow の `entity__dimension`）で、経路を参照側に書かせる。
3. **曖昧性解決は「事前固定」と「検証時エラー」の 2 通り。** 黙って最短経路を選ぶのは Cube の Dijkstra だけである。そのため diamond では views が必要になる。MetricFlow は ambiguous path を検証時に落とす。さらに 2 ホップ上限を持つ。
4. **追加の指定なしに 1:N 方向の到達を許す製品は無い。** 各製品の対応は次のとおり。

   | 製品 | 1:N 到達への対応 |
   | --- | --- |
   | MetricFlow | fan-out を禁止 |
   | Cube | `sub_query: true` ＋集約を要求 |
   | Looker / Malloy | symmetric aggregate で補正 |
   | Hightouch | 件数述語を強制 |

   現行の pickset 構造は、述語の到達を N:1 に限り、1:N は集約サブセグメントに寄せる。この構造は先行事例に広く支持される。
5. **複数経路の回避策として「同一物理テーブルを複数 dataset として宣言する」手法は先行事例が厚い**（Looker の `from:` 別名、MetricFlow の entity 多重宣言、Cube の cube 分割）。`semantic-model.md` は既にこの手法を採用済みである（`fact_service_by_holder` / `fact_service_by_payer`）。

T2 述語から到達列を参照する構文を決める（TASK-18） への入力として、3 案を pros / cons 付きで整理した（案 1: 2 部ドット記法 `field: "dim_products.CATEGORY"` / 案 2: 構造化参照 `{dataset:, field:}` / 案 3: path または `via` で経路を明示）。調査の推奨は**案 1 ＋ 経路一意性の検査への昇格**である。将来拡張として案 3 の `via` を予約する。

あわせて次が分かった: **`semantic-model.md` の「Apache Ossie との差分」表に行を足す必要は無い**（到達列参照は `segment-spec.md` 側の構文であり、semantic model の宣言形式を変えない）。
<!-- SECTION:FINAL_SUMMARY:END -->
