---
updated_date: '2026-12-26T18:38:08Z'
id: decision-86
title: T15 golden比較は qualify 後の文字列一致にする
date: '2026-12-26T18:36:40Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-13（T15）

R3が parse_one と qualify による正規化を検証した。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
qualify(dialect="", validate_qualify_columns=False, quote_identifiers=True) の後、.sql(dialect="", pretty=True, comments=False, normalize_functions="upper") で比較する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
golden上の識別子は小文字になる想定である。

### 決定の関係

- この決定は decision-40（T6 正規形の dialect は ANSI (sqlglot の中立 dialect) にする）を前提にする。比較の dialect をANSIに揃えた
- この決定は decision-45（T7 識別子は常に二重引用符で囲む）を前提にする。識別子を常に引用する規則に合わせて quote_identifiers=True にした
- この決定は decision-95（T19 qualify に渡す直前に識別子の引用符を外す）に一部を更新された。比較手順に、qualify の前に引用符を外す処理を追加した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
AST比較は実測の判定が同じで、差分が読みにくい。simplify は a OR TRUE で WHERE節を削除する。
<!-- SECTION:ALTERNATIVES:END -->

