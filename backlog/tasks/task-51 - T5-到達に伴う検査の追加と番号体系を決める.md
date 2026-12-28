---
id: TASK-51
title: T5 到達に伴う検査の追加と番号体系を決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:44Z'
updated_date: '2026-12-26T18:42:26Z'
field_updated_at:
  labels: '2026-12-26T18:38:51.311Z'
  content: '2026-12-26T18:42:01.836Z'
  assignee: '2026-12-26T18:42:26.483Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-7
  - TASK-18
  - TASK-29
  - TASK-40
references:
  - 仕様書
  - テストケースと-golden
  - checks
decisions:
  - decision-33
  - decision-34
  - decision-35
  - decision-36
  - decision-37
  - decision-38
  - decision-39
ordinal: 51000
workflow_history:
  - at: '2026-12-26T18:16:45Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

到達を許したことで必要になる検査を追加し、番号体系を決める。`test-cases.md` の N ケースも同じチケットで更新する。検査番号と N ケースが 1:1 で対応しているためである。

追加候補（T1（TASK-7） の Resolution で具体化した）:

| 検査 | 置き場所 | 根拠 |
| --- | --- | --- |
| 各データセットが population への経路をちょうど 1 本だけ持つ（関係のグラフが木であること） | semantic model 単体 | T1 の決定 9。検査 7 は閉路の非存在しか見ていない |
| `cardinality` が enum の 3 値のいずれかであること | semantic model 単体 | T1 の決定 7。T23（TASK-22） が値域を書く |
| `to` が population で `on` の `to` 列が `population_key` なら `cardinality` は `many_to_one` か `one_to_one` | semantic model 単体 | T1 の決定 7 |
| 起点から到達先へ、形の規則 `(1:N)* → (N:1)*` を満たす経路が存在すること | Stage 2 | T1 の決定 3 と 9。T22（TASK-21） のパターン 4 と 5 が該当する |
| 到達先データセットの field が実在すること | Stage 2 | 検査 5 / 7 の拡張 |
| メトリック式が参照するデータセットへ、一側へのホップだけで到達できること | Stage 2 | T1 の決定 5c。多側の列は参照できない |

決めること:

- 各検査を `segment-spec.md` の Stage 2 と `semantic-model.md` の単体検査のどちらに置くか。判定の基準は「semantic model 単体で決まるか、セグメント仕様との突き合わせが必要か」である
- 既存の番号（`segment-spec` の 1〜12、`semantic-model` の 1〜7）に末尾追加するか、番号を再編するか
- `test-cases.md` の N1〜N19 をどう更新するか

### 前提

- `test-cases.md` の「空けたままにするセル」に「`aggregate_subsegment.dataset` から `population` への経路が複数あるかどうか」の行がある。理由は「現行の Validation に対応する検査項目が無い。将来ここに検査が追加されたら本表から削る」。このチケットで削ることになる。

---
元ファイル: `docs/wayfinder/tickets/T5-validation-additions.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 到達で必要になる各検査を、segment-spec の Stage 2 と semantic-model 単体検査のどちらに置くか決める
- [x] #2 検査番号を末尾追加にするか再編するか決める
- [x] #3 test-cases.md の N ケースを検査番号に合わせて更新する
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

検査番号は segment-spec も semantic-model も全面的に振り直した。
semantic model だけで判定できる検査は semantic-model に置く。
経路の形の存在は、セグメント仕様との突き合わせが要るので Stage 2 に置く。

- `cardinality` の enum は検査 3 の拡張で見る。専用の検査は足さない。
- 到達先 field の実在は、T2 が広げた既存検査で足りる。
- 末尾追加は続けない。番号が飛んでいて、仮番号も残っていた。

チケット本文の根拠列にある T1 の決定番号は誤りがあり、Resolution で訂正した。

### Resolution

チケット本文の根拠列（14〜21 行目）を T1 本文の決定番号と突き合わせたところ、複数箇所で引用が誤っていた。

| 記載 | 実際の内容 | 正しい番号 |
| --- | --- | --- |
| 経路の一意性 → 「決定 9」 | 決定 9 は時点解決（`on` を AND で並べる） | 決定 10（経路は自動導出する。一意性は不変条件が保証する） |
| `cardinality` の enum 検査 → 「決定 7」 | 決定 7 は「メトリック式は多側の列を参照できない」 | 決定 8（`cardinality` を関係に宣言させる） |
| `cardinality` × `population_key` 整合 → 「決定 7」 | 同上 | 決定 8 |
| 経路の形の存在 → 「決定 3 と 9」 | 決定 9 は時点解決 | 決定 3 と 10 |
| メトリック式は一側へのホップのみ → 「決定 5c」 | T1 に決定 5c は存在しない | 決定 7 |

以下、決定ごとに置き場所と検査本文を確定する。

---

#### 1. `cardinality` × `population_key` 整合の前提を明文化する

この検査の唯一の根拠は「population は基準時刻に 1 行だけ持つ（SCD 構造を持たない）」という一文だった。T1 本文にはこの一文が書かれているが、出典・強度つきの前提表の外に置かれていた。

`CONTEXT.md` の用語「基準時刻」（「セグメントが評価される時刻。生成する SQL では `CURRENT_DATE` か `CURRENT_TIMESTAMP` となる」）と「サブドメイン一覧」（本ツールは Authoring サブドメインに限る。Analitics のような過去時点を扱うサブドメインは別スコープ）を組み合わせると、この一文は Authoring サブドメインの範囲内では概念上導ける。前提表に出典・強度つきで加え、この検査をスコープに含める。

#### 2. `cardinality` が enum の 3 値であることは、既存検査 3 の拡張で見る

新しい検査番号は割らない。`semantic-model.md` の検査 3「field と metrics では `datatype` が宣言され、enum のいずれかの値であること」を、`relationships[].cardinality` にも広げる。field/metric の `datatype` と同じ形の検査であり、対象を 1 行広げるだけで済む。T23（TASK-22） が「`many_to_many` を弾く検査を別に足すか」を open にしていたが、この拡張で足りる。enum の値域が 3 つ（`many_to_one` / `one_to_many` / `one_to_one`）なので、`many_to_many` は検査 3 でそのまま落ちる。T23 は本チケットで完了させた。

#### 3. 経路の一意性（木であること）は semantic model 単体の検査

T1 決定 10 の「各データセットは population への経路をちょうど 1 本だけ持つ」を検査に昇格させる。

検査の対象は `relationships` を `from` / `to` の向きを無視した**無向グラフ**として見たときの構造である。有向グラフに閉路が無くても（既存検査 7 を満たしても）、同じデータセットが 2 つの異なる経路から共有されると無向グラフには閉路ができる。

```mermaid
flowchart LR
    DM["dim_members<br/>population"]
    FO["fact_orders"]
    FOL["fact_order_lines"]
    FR["fact_returns"]
    DP["dim_products<br/>1つに統合（違反）"]
    FOL -->|"N:1"| FO
    FR -->|"N:1"| FO
    FO -->|"N:1"| DM
    FOL -->|"N:1"| DP
    FR -->|"N:1"| DP
```

`dim_products` から `dim_members` への単純路（無向）は `fact_order_lines` 経由と `fact_returns` 経由の 2 本ある。有向グラフとしては閉路が無いので既存検査 7 は通ってしまう。回避は T1 決定 10 と同じで、`dim_products_ordered` / `dim_products_returned` のように関わり方の数だけデータセットを分けて宣言することである。

検査本文は次の 1 文にする。到達不能（0 本）と複数経路（2 本以上）を、違反パターンを分けずに 1 つの検査で検出する（Q4 で確認済み）。population が複数宣言されているモデルで、同じ連結成分に population が 2 つ入ってしまう場合も、この文言のまま「合計本数が 2」として落ちる。

> 各データセットから、`population_key` を持つ全データセットへの単純路の本数の合計が、ちょうど 1 本であること。

置き場所は semantic model 単体である。セグメント仕様と突き合わせなくても判定できる。

#### 4. 経路の形の存在は Stage 2 の検査

T1 決定 3（経路の形 `(1:N)* → (N:1)*`）と決定 10（経路の自動導出）から、セグメント仕様が名指しした起点と到達先の間に、この形を満たす経路が存在することを検査する。木であることは決定 3 で決めた「経路が存在すること」の前提であり、決定 10 で決めた「一意性」の前提の上に立つ。この検査だけは、どの 2 つのデータセットが名指しされたかというセグメント仕様側の情報が要るため、置き場所は Stage 2 である。

#### 5. 到達先データセットの field が実在する検査は、既存検査で足りる

T2（TASK-18） が検査 5 / 7 / 8 の文言をすでに「起点（`population` または `dataset`）または到達先の field 名である」に拡張済みである。新しい検査番号は不要。

#### 6. 「メトリック式は一側へのホップのみ」の検査は、番号の確定だけが残っていた

T4（TASK-40） 決定 5 が `semantic-model.md` に実装済みである。番号を確定する。

#### 7. 番号体系は全面的に振り直す

`segment-spec.md` は検査 13 / 14 が末尾に飛んでいた。`semantic-model.md` は検査 10 / 11 が「番号は仮」のままだった。今回の追加でさらに検査が増えるため、ここで一度だけ振り直す。既存の検査を指しているのは、まだ実装の無い他チケットの Resolution 本文だけであり、今が最も安いタイミングである。

新しい検査を挿入する位置は、既存の検査の並びをできるだけ動かさず、関連する既存検査の直後に置いた。`segment-spec.md` の新設検査（経路の形の存在）は Stage 2 の末尾に追加し、`semantic-model.md` の新設検査（経路の一意性・`cardinality` 整合）は検査 7（閉路無し）の直後に挿入した。

**`segment-spec.md`**

| 新 | 旧 | 検査 |
| --- | --- | --- |
| 1 | 1 | `version` が `"0.0.1"` |
| 2 | 2 | `kind` の判別・必須フィールド |
| 3 | 3 | `op` / `value` の形 |
| 4 | 13 | 参照トークンのドット 0〜1 個 |
| 5 | 4 | `population` の妥当性 |
| 6 | 5 | `attribute_subsegment` 述語 field |
| 7 | 6 | `aggregate_subsegment.dataset` の妥当性 |
| 8 | 7 | `aggregate_subsegment` 述語 field |
| 9 | 8 | `{kind: field}` の X |
| 10 | 9 | `having.metric` name |
| 11 | 10 | op / datatype 整合 |
| 12 | 11 | value スカラー型 |
| 13 | 12 | `{kind: field}` X の datatype |
| 14 | 14 | 多側へのホップの入れ子 |
| 15 | （新設） | 経路の形 `(1:N)* → (N:1)*` を満たす経路が存在する |

**`semantic-model.md`**

| 新 | 旧 | 検査 |
| --- | --- | --- |
| 1〜7 | 1〜7 | 変更なし |
| 8 | （新設） | 経路の一意性（木であること） |
| 9 | （新設） | `to` = population かつ `on.to` = `population_key` なら `cardinality` は `many_to_one` か `one_to_one` |
| 10 | 8 | データセットの `id` にドット無し |
| 11 | 9 | field の `name` にドット無し |
| 12 | 10 | メトリック式は一側へのホップのみ |
| 13 | 11 | `default_value` と datatype 互換 |

`test-cases.md` の N ケースも同時に振り直した。既存の N1〜N23 は「検査」列の値だけを新番号に置き換え、ID 自体も欠番が出ないよう詰め直した。新設した検査には N15・N19・N24〜N26・N29・N30 を割った。N29・N30 は T4（TASK-40） が「番号の割当と N ケース追加は T5 に送る」としていた 2 検査（メトリック式は一側へのホップのみ、`default_value` の型互換）に、このチケットで初めて N ケースを割ったものである。

「空けたままにするセル」から「`aggregate_subsegment.dataset` から `population` への経路が複数あるかどうか」の行を削除した。検査 8（新）が検査するためである。

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `segment-spec.md` | Validation の番号を振り直し。検査 15 を新設 | **本チケットで完了** |
| `semantic-model.md` | Validation の番号を振り直し。検査 8・9 を新設。検査 3 の文言を拡張 | **本チケットで完了** |
| `semantic-model.md` | Relationships に `cardinality` を追加（T23（TASK-22） の内容） | **本チケットで完了** |
| `test-cases.md` | N ケースの番号を振り直し。N15・N19・N24〜N26・N29・N30 を追加。「空けたままにするセル」から 1 行削除 | **本チケットで完了** |
| `test-cases.md` | テスト用 semantic model の `rental_to_member` に `cardinality: many_to_one` を追加（最小差分） | **本チケットで完了** |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T16（TASK-14） | `sql-generation.md` 執筆時、本チケットの新しい検査番号（特に検査 8・9・15）を参照する |
| T17（TASK-15） | N15・N24〜N26 は `fact_order_lines` / `dim_products` / `fact_shipments` / `fact_returns` を含む多段構成が要る。テスト用 semantic model を拡張するときに、これらの N ケースへ具体的な YAML を補う |
| T23（TASK-22） | 本チケットで文書改修（Schema・Enumerations・Important Notes・Examples・Complete Example・Ossie 差分表）と、open だった決めること（`many_to_many` を弾く検査は検査 3 の拡張で足りる）を完了させた。ステータスを closed にしてよい |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| population 対象データセットは基準時刻に 1 行だけを持つ（SCD 構造を持たない） | `CONTEXT.md` の用語「基準時刻」「サブドメイン一覧」。T1 本文が「Analytics サブドメインでは崩れうる」と明記 | **未検査。** Authoring サブドメインという前提の範囲内でのみ成り立つ概念上の性質 |
| 無向グラフとして閉路が無いことと「経路がちょうど 1 本」は同値 | 本チケットでの導出。`dim_products` の例で有向閉路無し・無向閉路有りの反例を確認した | **未検査。** 形式的な証明はしていない |
| 検査 5 / 7 / 8（新番号 6 / 8 / 9）は到達先 field の実在をすでに検査している | T2（TASK-18） 決定 7 の文言拡張 | **検査で保証される。** ただし到達先そのものが妥当な経路を持つかは検査 15 が別に見る |
| `many_to_many` は検査 3（拡張後）で落ちる | enum の値域が 3 つのみであること（`semantic-model.md` Enumerations） | **未検査。** 実装は無い |
| 検査 8・9・15 の SQL 上の振る舞い | 本チケットでは検討していない | **未検査。** T16（TASK-14） の担当 |
<!-- SECTION:FINAL_SUMMARY:END -->
