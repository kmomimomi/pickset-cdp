# C1 生成 SQL 規則の規範レベルを決める

- label: `wayfinder:grilling`
- parent: [SQL 生成規則の確定と期待 SQL の反映](../map-sql-generation.md)
- status: **closed**
- blocked-by: —

## Question

`sql-generation.md` はどこまでを規範として固定するか。`test-cases.md` の Golden cases に期待 SQL 文字列を書けるようにするのが最終目的。

- SQL テキストの正規形まで固定する
- 構造だけ固定し、識別子は実装裁量にする
- 論理プランの定義も含める

## Resolution

**SQL テキストの正規形まで固定する。** 3 層構造、サブセグメントのテンプレート、CTE 識別子の命名規則、`op` から SQL への対応表を全部規範にする。実装の仕様は「正規形を出すこと」になる。これにより、`test-cases.md` の各行に期待 SQL を一意に書ける。

最適化（CTE の inline 化など）を許すかどうかは別の決定として切り出す（[T14 最適化の許容範囲を決める](./T14-optimization-scope.md)）。論理プランは `sql-generation.md` の範囲に含めない（`CONTEXT.md` が別概念として定義済み）。
