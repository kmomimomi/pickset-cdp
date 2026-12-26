---
id: TASK-8
title: T10 集合式の描画と CTE 化方針を決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:15Z'
updated_date: '2026-12-26T18:42:03Z'
field_updated_at:
  labels: '2026-12-26T18:38:53.259Z'
  content: '2026-12-26T18:42:03.742Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-62
references:
  - 仕様書
  - sql-builder
decisions:
  - decision-58
  - decision-59
  - decision-60
  - decision-61
  - decision-62
ordinal: 8000
workflow_history:
  - at: '2026-12-26T18:16:15Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`intersect` / `union` / `except` の描画と、生成 SQL 全体の骨格を決める。

決めること:

- 3 層構造（サブセグメントの CTE / 内部ノードの CTE / 最終 `SELECT`）を規範にするか
- 全ノードを CTE に切り出すか、2 項なら最終 `SELECT` に直接書くか
- 演算子の優先順位による誤解釈をどう防ぐか。SQL 標準では `INTERSECT` が `UNION` / `EXCEPT` より強く、`UNION` と `EXCEPT` は左結合になる。そのため `A INTERSECT B UNION C` は `(A INTERSECT B) UNION C` と読まれる。全ノードを CTE に切り出す方法と、明示的に括弧で囲む方法がある
- `except` に 3 項以上を書いたとき（左結合）どう展開するか
- `DISTINCT` を付けるか。`UNION` 自体は重複を排除するが、各 `SELECT` 側に必要かどうかは別の判断になる
- population を 1 つの関係として抽象化するか

population の扱いには 2 案ある。

| 案 | 形 |
| --- | --- |
| 直書き | 各サブセグメントで `FROM warehouse.dim_members AS p` と書く |
| 抽象化 | `WITH population AS (SELECT ... FROM warehouse.dim_members)` を 1 つ置き、各サブセグメントはそれを参照する |

抽象化案を選ぶと、将来 population が SCD 管理になったときの差し替え点が 1 箇所に閉じる。Analytics の「配信当時の母集団」がこれに当たる。代償は、期待 SQL の文字列が全ケースで変わることである。

### 前提

- `CONTEXT.md` の「参考：セグメントの階層構造」に概念説明用の SQL がある。規範ではない。
- `segment-spec.md` の `intersect` / `union` / `except` は `nodes` が 2 個以上である。

---
元ファイル: `docs/wayfinder/tickets/T10-set-expression-rendering.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 サブセグメントのCTE、内部ノードのCTE、最終SELECTの3層構造の内部ノード部分の形を決める
- [x] #2 全ノードをCTEに切り出すか、2項なら最終SELECTに直接書くかを決める
- [x] #3 INTERSECT / UNION / EXCEPT の優先順位による誤解釈を防ぐ方法を決める
- [x] #4 3項以上の except の展開方法を決める
- [x] #5 各SELECTに DISTINCT を付けるかを決める
- [x] #6 population を1つの関係として抽象化するかを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

内部ノード（intersect / union / except）は項数によらず常にCTEにする。1つのYAMLノードは1つのCTEになる。

- 2項を最終SELECTに直接書く形は採らない。最適化としてT14に委ねた。
- 3項以上をペアごとの中間CTEに分解しない。同じ演算子の連続は曖昧にならないためである。
- DISTINCTは付けない。付けるとJOINで増えた重複が隠れるためである。
- population は直書きにする。CTEへの抽象化は0.0.1で使う場所がなく、期待SQL全件が変わる。

### Resolution

**内部ノード（`intersect`/`union`/`except`）は、項数によらず常に CTE 化する。1 つの YAML 集合式ノードが、常に 1 つの CTE になる。** `DISTINCT` は各 `SELECT` 側に付けない。population は直書きのままにする。

3 層構造（サブセグメントの CTE / 内部ノードの CTE / 最終 `SELECT`）を規範にすることは C1 生成 SQL 規則の規範レベルを決める（TASK-1） で決定済みである。本チケットはその内部ノードの CTE 部分の具体的な形を決める。

`test-cases.md` の G10（`except` 3 項・左結合）と G11（`except` の内側に `union` が入れ子）を例に示す。

```sql
-- G10: {kind: except, nodes: [A, B, C]}
WITH
  s_1 AS ( ... ),  -- A
  s_2 AS ( ... ),  -- B
  s_3 AS ( ... ),  -- C
  n_except_3f9a1c02 AS (
    SELECT "MEMBER_ID" FROM s_1
    EXCEPT
    SELECT "MEMBER_ID" FROM s_2
    EXCEPT
    SELECT "MEMBER_ID" FROM s_3
  )
SELECT "MEMBER_ID" FROM n_except_3f9a1c02
```

```sql
-- G11: {kind: except, nodes: [X, {kind: union, nodes: [A, B]}]}
WITH
  s_x AS ( ... ),
  s_a AS ( ... ),
  s_b AS ( ... ),
  n_union_7d21ab90 AS (
    SELECT "MEMBER_ID" FROM s_a
    UNION
    SELECT "MEMBER_ID" FROM s_b
  ),
  n_except_5e6f0134 AS (
    SELECT "MEMBER_ID" FROM s_x
    EXCEPT
    SELECT "MEMBER_ID" FROM n_union_7d21ab90
  )
SELECT "MEMBER_ID" FROM n_except_5e6f0134
```

`n_except_3f9a1c02` と `n_except_5e6f0134` は、内容から機械的に決まるハッシュ値の例示であり、実際の値は決定3の式で計算する。

#### 決定1: 内部ノードは常に CTE 化する

演算子が異なるノードが同じネストに混在しても（`except` の中に `union` が入れ子になる G11 のように）、それぞれが独立した CTE になるため、演算子の優先順位による誤解釈は構造的に発生しない。1 つの CTE の本体には、常にちょうど 1 種類の演算子しか現れない。

2 項ノードでも省略せず CTE 化する。「2 項なら最終 `SELECT` に直接書く」という縮約は行わない。これは最適化として T14 最適化の許容範囲を決める（TASK-12） が扱う余地であり、本チケットが定める正規形の対象外にする。

#### 決定2: 1 YAML ノード = 1 CTE。項数で分解しない

`{kind: except, nodes: [A, B, C]}` のように `nodes` が 3 個以上でも、CTE を 1 個だけ作る（G10 の例）。ペアごとに中間 CTE へ分解する（`n_except_h1`、`n_except_h2` のように 2 個作る）方式は採らない。

同じ演算子が連続する場合、演算子を並べても曖昧性は生じない。決定1が対策する曖昧性は、異なる演算子が混在するケースに限られる。CTE の数は、生成 SQL の複雑さの指標として、YAML の集合式ノードの数と 1 対 1 に対応する。

`except` は左結合と定義されているため（`segment-spec.md`）、`nodes` の並び順のまま `EXCEPT` を連ねれば、常に「先頭から順に後続を除く」という意味になる。

#### 決定3: 内部ノード CTE のハッシュ入力

**演算子文字列と、`nodes` 配列の各要素（子）の CTE 名を、書かれた順序のまま連結してハッシュする。** T7 識別子の命名規則を決める（TASK-62） が CTE 名の形式を `n_<演算子>_<hash8>` で確定しているが、ハッシュに何を入力するかは本チケットに委ねられていた（T7 の申し送り表）。

子が末端のサブセグメントであれば、そのサブセグメント CTE 名（`s_<attr|agg>_<hash8>`）を使う。子がさらに別の内部ノードであれば、そちらのノードのハッシュを先に計算してから、その CTE 名を使う（ボトムアップに計算する）。

`intersect` / `union` のような可換な演算子でも、子の並び順を正規化（ソート等）しない。書かれた順序のまま連結する。理由は 2 つある。第一に、T7 が採用した連鎖ハッシュ（到達 JOIN の別名）も、前のホップの別名を単純に連結するだけで、正規化はしていない。同じ方針で揃える。第二に、異なる順序で書かれた同じ集合を横断して同一の CTE に再利用する効果は、実際にどれだけの場面で起きるかの裏付けが無く、正規化を導入する複雑さに見合わない。

#### 決定4: `DISTINCT` は各 `SELECT` 側に付けない

`UNION` / `INTERSECT` / `EXCEPT` の非 `ALL` 形は、オペランドの片側だけに重複行があっても、最終的な結合結果から重複を除去する（決定3の前提の表を参照）。この性質により、`population_key` の重複なし集合という不変条件は、集合演算子を通すたびに自動的に保たれる。

各サブセグメント・各内部ノードの `SELECT` に、防御的な `DISTINCT` を追加しない。追加すると、到達 JOIN の fan-out で population の行が意図せず重複した場合（T11 属性サブセグメントの正規形を決める（TASK-9） が扱う問題）に、その重複を黙って消してしまい、宣言違反が表面化しなくなる。C2 集約サブセグメントの正規形と 0 行キーの既定値規則を決める（TASK-2） や T11 が選んでいる「未宣言・想定外の状態を黙って補正しない」という方向と揃える。

#### 決定5: population は直書きのままにする

`WITH population AS (SELECT ... FROM warehouse.dim_members)` による抽象化はしない。各サブセグメントで `FROM warehouse.dim_members AS p` と書く（`CONTEXT.md` の参考 SQL と同じ形）。

population の SCD 管理は Analytics サブドメインの「配信当時の母集団」の話であり、`map-sql-generation.md` の Out of scope に明記された 0.0.1 の対象外である。抽象化を今入れても使う場所が無く、`test-cases.md` の期待 SQL 全件が変わる代償だけが先に発生する。SCD 対応が必要になった時点で `FROM warehouse.dim_members AS p` を `FROM population AS p` に機械的に置き換えるだけで移行できるため、今から抽象化しておく理由が薄い。

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `docs/spec/sql-generation.md` | 決定1〜5を「9. 集合式」節に正典として書き込む | T16（TASK-14） |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T11（TASK-9） | 決定4により、T10 は `SELECT` 側への一律の防御的 `DISTINCT` を追加しない方針にした。到達 JOIN で population の行が重複したときの `DISTINCT` 対応は、引き続き T11 が独立に判断する論点として残る |
| T14（TASK-12） | 正規形は「内部ノードは常に CTE 化、1 YAML ノード = 1 CTE」に確定した（決定1・決定2）。「サブセグメントが 1 つだけのとき CTE を作らず直接書く」「同じ `dataset` と `where` を持つサブセグメント群を 1 つの CTE に縮約する」は、この正規形の上に乗る最適化として定義してよい。「全ノードを CTE に切り出すか」という論点自体は本チケットで決着済みなので、T14 では再度扱わない |
| T16（TASK-14） | 決定1〜5をそのまま `sql-generation.md` の集合式節に反映する。特に決定3のハッシュ入力の式と、決定4・決定5の判断根拠 |
| T19 期待 SQL を埋める（TASK-17） | G8〜G11 の期待 SQL を、本決定の形（内部ノード常時 CTE 化、1 ノード = 1 CTE、`DISTINCT` 無し、population 直書き）で埋める |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 3 層構造を規範にすることは決定済みである | `C1-normative-level.md` の Resolution | 未検査。ドキュメントに明記された設計判断であり、これを強制する検査は無い |
| ANSI SQL の `UNION` / `INTERSECT` / `EXCEPT`（`ALL` 無し）は、オペランド内部の重複も含めて最終結果を重複なしにする | 一般的な SQL 標準の挙動。本チケットの検討中に DuckDB 1.x で実測して確認した（`a=(1,1,2)`, `b=(2,3)` で `UNION`→`(1,2,3)`、`INTERSECT`→`(2)`、`EXCEPT`→`(1)`） | 未検査。project の検査項目には無い一般的な挙動であり、実装が生成する SQL に対する自動検査ではない |
| 集合式の内部ノードの CTE 名は `n_<演算子>_<hash8>` である | T7 Resolution 命名規則表・申し送り表 | 未検査。T7 自身の設計判断であり、これを強制する検査は無い |
| population の SCD 管理は Analytics サブドメインの話で、0.0.1 の対象外である | `map-sql-generation.md` の Out of scope 節 | 未検査。ドキュメントに明記されているだけで、これを強制する検査は無い |
<!-- SECTION:FINAL_SUMMARY:END -->
