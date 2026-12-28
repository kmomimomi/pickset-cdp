---
type: Groma Flow
title: セグメントを SQL に compile する
groma:
  id: compile-a-segment
---

セグメント仕様を SQL にするまでの順序。

## Steps

| From | To | Action |
| --- | --- | --- |
| [セグメントを書く人](../actors/%E3%82%BB%E3%82%B0%E3%83%A1%E3%83%B3%E3%83%88%E3%82%92%E6%9B%B8%E3%81%8F%E4%BA%BA.md "セグメントを書く人") | [CLI](../systems/pickset/containers/pickset-pickset/components/cli.md "cli") | モデルと仕様を渡す |
| [CLI](../systems/pickset/containers/pickset-pickset/components/cli.md "cli") | [タスク層](../systems/pickset/containers/pickset-pickset/components/tasks.md "tasks") | compile を呼ぶ |
| [タスク層](../systems/pickset/containers/pickset-pickset/components/tasks.md "tasks") | [semantic model パーサ](../systems/pickset/containers/pickset-pickset/components/semantic-model-parser.md "semantic-model-parser") | semantic model を検査する |
| [タスク層](../systems/pickset/containers/pickset-pickset/components/tasks.md "tasks") | [セグメント仕様パーサ](../systems/pickset/containers/pickset-pickset/components/segment-spec-parser.md "segment-spec-parser") | 仕様を検査する |
| [タスク層](../systems/pickset/containers/pickset-pickset/components/tasks.md "tasks") | [resolver](../systems/pickset/containers/pickset-pickset/components/resolver.md "resolver") | 参照を解決する |
| [タスク層](../systems/pickset/containers/pickset-pickset/components/tasks.md "tasks") | [planner](../systems/pickset/containers/pickset-pickset/components/planner.md "planner") | 論理プランを作る |
| [タスク層](../systems/pickset/containers/pickset-pickset/components/tasks.md "tasks") | [renderer](../systems/pickset/containers/pickset-pickset/components/renderer.md "renderer") | SQL を描画する |
