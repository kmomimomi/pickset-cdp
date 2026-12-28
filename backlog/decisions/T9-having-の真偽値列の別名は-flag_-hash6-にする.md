---
updated_date: '2026-12-26T18:37:54Z'
id: decision-57
title: T9 having の真偽値列の別名は flag_<hash6> にする
date: '2026-12-26T18:36:21Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-64（T9）

T7 の命名規則表には、kind: sql の having が返す列が無かった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
タグ展開して sqlglot で正規化した式を sha256 にかけ、先頭 6 桁を使う。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
後に T27 が hash6 を外した。この列は a_<hash8> で修飾され、1 つの事前集約に 1 本しか無いためである。

### 決定の関係

- この決定は decision-42（T7 全識別子を内容から決定的に名付け、連番は使わない）を一部を更新する。命名規則表に真偽値列を追加
- この決定は decision-122（T27 key・メトリック・flag の列名からハッシュを外す）に一部を更新された。真偽値の列の別名を `flag_<field>` に変えた
<!-- SECTION:CONSEQUENCES:END -->

