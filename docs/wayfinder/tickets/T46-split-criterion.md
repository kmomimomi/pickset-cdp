# T46 後置と内置の分かれ目の基準を決める

- label: `wayfinder:grilling`
- parent: [判定の単位と配信先の単位の分担](../map-population-and-delivery-unit.md)
- status: open
- blocked-by: —

## Question

単位の読み替えを、後置（判定のあと）と内置（条件の集合式の中）のどちらに置くか。「後置の読み替えが条件の述語を必要とするなら、内置へ移す」という基準でよいか。

## 背景

ケース B は「決済アプリを使った人のうち、2020 年以降に開始した契約を持つ人を抽出し、その契約に配信する」である。

- 判定の単位が `user_id` なら、後置は `start_date >= 2020-01-01` と契約プランの条件を、もう一度書く。条件が 2 か所に出る。
- 判定の単位が契約で、決済アプリの集計値を人から契約へ持ち上げられるなら、条件は 1 回で済み、後置は述語を要らない。

次の SQL は、後者を DuckDB で実行した結果である（`[('C1',)]`）。

```sql
WITH
people AS (SELECT user_id FROM payment_history GROUP BY user_id HAVING COUNT(transaction_id) >= 1),
contracts_y AS (SELECT c.contract_id FROM contract c
  WHERE c.start_date >= DATE '2020-01-01'
    AND EXISTS (SELECT 1 FROM plan p WHERE p.plan_code = c.plan_code)),
lifted AS (SELECT l.contract_id FROM user_contract_link l WHERE l.user_id IN (SELECT user_id FROM people))
SELECT contract_id FROM contracts_y INTERSECT SELECT contract_id FROM lifted
```

反例もある。判定の単位が `user_id` のまま、後置が ① の述語を再利用すると、「契約を持つが条件 Y を満たす契約が無い人」は受信者が 0 件になる。

## 決めること

1. 基準を採るか。採るなら、述語を「必要とする」とは何を指すか（同じ列を参照する、同じデータセットを参照するなど）。
2. 基準を採らないなら、代わりの分かれ目は何か。
3. 判定の単位は「条件の主語」に取る、という指針をモデリングガイドに書くか（書くなら別チケット）。

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 上の SQL は C1 を返す | この会話での DuckDB 実行 | 未検査。リポジトリにテストが無い |
| population を契約にすると、決済アプリ利用の集約が検査 7 で落ちる | この会話での compile。`resolver.py` の検査 7 | 検査で保証される |

## やること

1. 上の 3 点を grilling で決める。
2. 決定を Resolution に書く。
3. 述語の再利用を避けられない例が見つかったら、Resolution に書き写す。
