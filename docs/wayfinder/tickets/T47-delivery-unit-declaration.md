# T47 チャネルが要求する単位をどこで宣言するか決める

- label: `wayfinder:grilling`
- parent: [判定の単位と配信先の単位の分担](../map-population-and-delivery-unit.md)
- status: open
- blocked-by: —

## Question

アプリ Push は `user_id`、SMS は `contract_id` を要求する。この「チャネルが要求する単位」を、どこに宣言するか。

## 背景

候補は 3 つある。

| 候補 | 内容 |
| --- | --- |
| semantic model | コミュニケーション単位とそのキーを、データセットの列として宣言する |
| セグメントの出力契約 | セグメントが出す `delivery_key` の単位を宣言する |
| オーケストレーションのチャネル定義 | チャネルごとに、必要な単位を宣言する。本リポジトリの外 |

オーケストレーションがチャネル定義を持つ場合、契約の側には「どの単位のキーを出せるか」を表す情報が要る。これを決めると、`delivery_key` の中身が決まる。

配信先を選ぶ規則（代表契約など）は、オーケストレーションが持つ。契約の側には、規則が参照する列（`is_primary_contract`）が、semantic model にあることだけを求める。規則の記述形式は決めない。

## 決めること

1. 宣言場所を 3 候補から選ぶか、組み合わせるか。
2. `delivery_key` は、セグメントが出力する列か、オーケストレーションが後で付ける列か。
3. 1 つのセグメントが、複数のチャネル（`user_id` と `contract_id`）へ出せることを、契約でどう表すか。

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `delivery_key` は予約済みで、`population_key` とは別の列名である | `CONTEXT.md` の delivery_key の項 | 未検査。実装に使う箇所が無い |
| `output-contract.md` は未作成である | `docs/spec/` に無い。[T16](./T16-write-sql-generation.md)、[T19](./T19-fill-expected-sql.md) が参照している | 未検査 |

## やること

1. 上の 3 点を grilling で決める。
2. 決定を Resolution に書く。
