# T3 多段キー解決の正規形を決める

- label: `wayfinder:grilling`
- parent: [SQL 生成規則の確定と期待 SQL の反映](../map-sql-generation.md)
- status: **closed**
- blocked-by: [T1 到達グラフと JOIN 導出規則を決める](./T1-reachability-graph.md)
- assignee: t.kodama@datumstudio.jp

## Question

`aggregate_subsegment` の `dataset` が `population_key` 列を自分で持たないときの、事前集約サブクエリの内側を確定する。明細 → 伝票 → 会員のように、キー解決が 2 ホップ以上になるケースである。

```sql
LEFT JOIN (
  SELECT o.MEMBER_ID AS k0, SUM(l.AMOUNT) AS m0
  FROM warehouse.fact_order_lines AS l
  JOIN warehouse.fact_orders AS o ON l.ORDER_ID = o.ORDER_ID   -- 関係を辿って寄せる
  GROUP BY o.MEMBER_ID
) AS a0 ON p.MEMBER_ID = a0.k0
```

決めること:

- `GROUP BY` に何を置くか。最終ホップの `to` 側データセットの列か、population 側の列か
- 中間テーブルの JOIN 種別と別名
- 1 ホップのときと形を分けるか。分けると期待 SQL が 2 系統になる。分けないと、1 ホップの単純なケースでも population を 2 回参照して重くなる
- `CONTEXT.md` の集約サブセグメントの記述を書き換える文言。現在は「対象のデータセットは population の `population_key` と同じ値域の列を**自分の列として 1 本持つ**」と書かれており、多段を排除している

## 前提

- 外側の形は [C2 集約サブセグメントの正規形と 0 行キーの既定値規則を決める](./C2-aggregate-normal-form.md) で確定済みである。population への `LEFT JOIN` と、`default_value` の宣言駆動 `COALESCE` になる。このチケットはサブクエリの内側だけを決める。

## Resolution

正規形（明細 → 伝票 → 会員の 2 ホップ例）。

```sql
LEFT JOIN (
  SELECT o.MEMBER_ID AS k0, SUM(l.AMOUNT) AS m0
  FROM warehouse.fact_order_lines AS l
  LEFT JOIN warehouse.fact_orders AS o ON l.ORDER_ID = o.ORDER_ID
  GROUP BY o.MEMBER_ID
) AS a0 ON p.MEMBER_ID = a0.k0
```

**決定1（GROUP BY 対象）**: 最終ホップの to 側データセットの列に置く。population は内側で参照しない。

**決定2（中間ホップの JOIN 種別）**: `LEFT JOIN`。T1 決定6「一側へのホップは `LEFT JOIN`」の演繹である。対応行が無い中間ホップがあっても、`GROUP BY` に無駄な NULL グループが 1 つ増えるだけで、population 結合時に落ちるため結果は変わらない。T22 パターン1の具体例も同じ形で書かれており、整合している。

**決定3（1 ホップとの形統一）**: 分けない。1 ホップは「中間ホップが 0 回」の特殊形として同じ規則に収まる。population を内側で参照しないため、分ける理由自体が生じない。

**決定4（別名）**: 本チケットでは決めない。T7 が「到達で JOIN したテーブルの別名」を「未定」と明記しているため、「複数ホップがあるとき区別可能な別名が必要」という要件だけを T7 に申し送る。

### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `CONTEXT.md` | 集約サブセグメントの記述の「自分の列として 1 本持つ」を、多段ホップを許容する形に書き換える | **本チケットで完了** |

### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| [T7](./T7-identifier-naming.md) | 中間ホップ（到達で JOIN したテーブル）の別名規則。複数ホップがあるとき区別可能な別名が必要 |
| [T22](./T22-path-shape-cases.md) | パターン1の具体例（`LEFT JOIN`・`o.MEMBER_ID` で `GROUP BY`）は本チケットの決定と整合している |
| [T16](./T16-write-sql-generation.md) | `sql-generation.md` 執筆時、集約サブクエリ内側の多段キー解決の形として本チケットの決定を反映する |
| [T19](./T19-fill-expected-sql.md) | 多段キー解決を使う golden case（T22 パターン1等）の期待 SQL に本チケットの形を適用する |

### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 一側へのホップは `LEFT JOIN` である | T1 Resolution 決定6 | **未検査。** T1 自身も「実 DB でも sqlglot でも実行していない」と明記 |
| キー解決の中間ホップも決定6の対象場面に含まれる | T1 本文の場面表（1 行目：キー解決） | **未検査。** 「キー解決の中間ホップ」に限定した明示的な記述は無く、本チケットでの解釈 |
| 各データセットから population への経路はちょうど 1 本 | `semantic-model.md` Relationships の Important Notes | **未検査。** 対応する検査項目が無い（`test-cases.md` の「空けたままにするセル」） |
| T22 パターン1の SQL が実際に動く | T22 チケットの前提表 | **未検査。** 実 DB でも sqlglot でも実行していない |
| 到達で JOIN したテーブルの別名は未定 | T7 チケット本文 | **未検査。** T7 は open のままであり、別名規則が決まれば前提が変わる |
