---
updated_date: '2026-12-26T18:37:31Z'
id: decision-1
title: C1 生成 SQL は SQL テキストの正規形まで規範にする
date: '2026-12-26T18:35:46Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-1（C1）

`test-cases.md` の Golden cases に期待 SQL の文字列を書けるようにしたい。`sql-generation.md` がどこまでを規範にするかを決める必要があった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
SQL テキストの正規形まで固定する。3 層構造、サブセグメントのテンプレート、CTE 識別子の命名規則、`op` から SQL への対応表を規範にする。論理プランは `sql-generation.md` の範囲に含めない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
実装の仕様は「正規形を出すこと」になる。`test-cases.md` の各行に期待 SQL を一意に書ける。CTE の inline 化などの最適化を許すかは T14 で決める。

### 決定の関係

- この決定は decision-42（T7 全識別子を内容から決定的に名付け、連番は使わない）に前提にされた。正規形まで固定する決定により命名が必要になった
- この決定は decision-58（T10 集合式の内部ノードは常にCTEにする）に前提にされた。3層構造を規範にする決定を前提に、内部ノードのCTEの形を決めた
- この決定は decision-76（T12 and / or / not の括弧は必要最小限にする）に前提にされた。出力テキストまでを規範にする決定を前提にした
- この決定は decision-91（T16 SQL生成の仕様を sql-generation.md 1本のリファレンスにする）に前提にされた。正規形を規範にする決定に基づいて仕様を書いた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
構造だけを固定して識別子を実装裁量にする案と、論理プランの定義も含める案は採らなかった。論理プランは `CONTEXT.md` が別の概念として定義している。
<!-- SECTION:ALTERNATIVES:END -->

