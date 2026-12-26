# T49 後置の読み替えの結合経路の出どころを決める

- label: `wayfinder:grilling`
- parent: [判定の単位と配信先の単位の分担](../map-population-and-delivery-unit.md)
- status: open
- blocked-by: [T46 後置と内置の分かれ目の基準を決める](./T46-split-criterion.md), [T47 チャネルが要求する単位をどこで宣言するか決める](./T47-delivery-unit-declaration.md)

## Question

後置の読み替え（例: `contract_id` → 持ち主の `user_id`）は、対応表を結合する。この結合経路を、オーケストレーションはどこから得るか。

## 背景

配信先を人にする後置の SQL は、`user_contract_link` を結合する。

```sql
with target as (上のSQL)
select user_id
from target
left join user_contract_link using (contract_id)
```

オーケストレーションがこの結合を作るには、対応表と結合キーを知る必要がある。候補は 3 つある。

| 候補 | 内容 |
| --- | --- |
| semantic model を読む | 関係（relationships）を辿って経路を求める。オーケストレーションが semantic model に依存する |
| 契約に載せる | オーサリングが「この単位からこの単位への読み替え」を出力する |
| オーケストレーションが別に持つ | 独自の対応表定義を持つ。二重管理になる |

後置の読み替えで、1 対多になる向き（`user_id` → その人の全契約）は、受信者が増える。fan-out の扱いも、ここで決める。

## 決めること

1. 3 候補のどれか。
2. 読み替えで 0 件、複数件になるときの契約。
3. 経路が複数あるとき（例: 契約の持ち主と、支払者）、どれを使うか。

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 到達できる経路の形は (1:N)* → (N:1)* である | `docs/spec/semantic-model.md` | 検査で保証される |
| 関係の cardinality は申告を信用する | どの文書にも書かれていない | **未検査** |

## やること

1. 上の 3 点を grilling で決める。
2. 決定を Resolution に書く。
