---
updated_date: '2026-12-26T18:38:10Z'
id: decision-91
title: T16 SQL生成の仕様を sql-generation.md 1本のリファレンスにする
date: '2026-12-26T18:36:43Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-14（T16）

決定チケットの結論を1文書にまとめる必要があった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
全12節で執筆し、理由、チケット番号、前提の保証強度は書かない。ファイルは分割しない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Addendum（T19作業中）で key_<物理列名>_<hash6> と <集約関数>_<物理列名>_<hash6> のハッシュ入力を追記した。a_<hash8> と s_<attr|agg>_<hash8> の入力は未定義のまま残した。

### 決定の関係

- この決定は decision-1（C1 生成 SQL は SQL テキストの正規形まで規範にする）を前提にする。正規形を規範にする決定に基づいて仕様を書いた
- この決定は decision-41（T7 到達 JOIN したテーブルの別名は連鎖ハッシュで導く）を前提にする。T7の命名規則を反映し、不足していたハッシュ入力を追記した
- この決定は decision-94（T19 識別子ハッシュは commit しないスクリプトで計算する）に一部を更新された。sql-generation.md の識別子節にハッシュ入力を追記させた
- この決定は decision-122（T27 key・メトリック・flag の列名からハッシュを外す）に一部を更新された。T16 が仕様に書いた `<hash6>` 付きの列名は、この決定で変わった。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
ファイル分割。segment-spec.md の1.35倍程度の分量なので行わない。
<!-- SECTION:ALTERNATIVES:END -->

