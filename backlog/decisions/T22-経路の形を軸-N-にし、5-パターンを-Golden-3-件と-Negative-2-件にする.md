---
updated_date: '2026-12-26T18:38:17Z'
id: decision-105
title: T22 経路の形を軸 N にし、5 パターンを Golden 3 件と Negative 2 件にする
date: '2026-12-26T18:36:52Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-21（T22）

T1 は経路の形を `(1:N)* → (N:1)*` に限った。表現できる形とできない形をテストケースに残す必要がある。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
軸 N の値域は `(N:1)*` / `(1:N)(N:1)` / `(1:N)(1:N)` / `(N:1)(1:N)` とする。パターン 1〜3 を G34〜G36、パターン 4 を N15（書き換え）、パターン 5 を N33（新規）にする。パターン 5 の逃がし先と `VALID_TO` が NULL の場合を「空けたままにするセル」に足す。期待 SQL は T19 で入れる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
チケット内の SQL は下書きで、規範ではない。テスト用モデルに `fact_rental_shipments` を追加した。経路の複数性の行は T5 が削除済みだった。

### 決定の関係

- この決定は decision-8（T1 経路の形は (1:N を 0 回以上) → (N:1 を 0 回以上) にする）を前提にする。経路の形の規則をテストケースにした
- この決定は decision-39（T5 検査番号を全面的に振り直す）を前提にする。segment-spec 検査 15 の番号に対応させた
- この決定は decision-92（T17 テスト用 semantic model は単一のまま拡張する）を一部を更新する。テスト用モデルに `fact_rental_shipments` を追加した
- この決定は decision-93（T18 観点軸を3本足し、経路の形とは分けて管理する）を前提にする。軸 K を細分する位置づけと、追加済みのメトリックに依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Negative を単純に 2 行足す: 既存の N15 がパターン 4 とほぼ同じ形で、同じ検査を 3 例で説明すると冗長になる。
- パターン 1 と 2 の違いの別注記: 不要と判断した。
<!-- SECTION:ALTERNATIVES:END -->

