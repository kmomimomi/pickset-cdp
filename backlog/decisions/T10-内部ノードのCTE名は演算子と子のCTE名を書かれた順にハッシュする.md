---
updated_date: '2026-12-26T18:37:56Z'
id: decision-60
title: T10 内部ノードのCTE名は演算子と子のCTE名を書かれた順にハッシュする
date: '2026-12-26T18:36:23Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-8（T10）

T7はCTE名の形を n_<演算子>_<hash8> と決めたが、ハッシュの入力は決めていなかった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
演算子文字列と子のCTE名を、書かれた順のまま連結してハッシュする。子が内部ノードなら先に子の名前を計算する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
intersect / union でも子の順序が違えば別の名前になる。

### 決定の関係

- この決定は decision-41（T7 到達 JOIN したテーブルの別名は連鎖ハッシュで導く）を前提にする。T7の命名規則と、正規化せず連結する連鎖ハッシュの方針を引き継いだ
- この決定は decision-87（T15 AND / OR の項は YAML の宣言順で描画する）に前提にされた。書かれた順で正規化しない原則を述語にも適用した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
可換な演算子で子をソートする案。再利用の効果に裏付けがなく、複雑さに見合わない。
<!-- SECTION:ALTERNATIVES:END -->

