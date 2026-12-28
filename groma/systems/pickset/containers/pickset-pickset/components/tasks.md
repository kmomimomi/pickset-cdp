---
type: C4 Component
title: タスク層
status: stable
groma:
  id: tasks
  parent: pickset-pickset
  code:
    - scanner: python
      file: src/pickset/tasks.py
      symbol: compile
description: サブコマンドと同じ名前の関数を持ち、各段階を順に呼ぶ。Python API の入口でもある。
---

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [src/pickset/tasks.py](../../../../../../src/pickset/tasks.py) | [src/pickset/semantic_model/parser.py](../../../../../../src/pickset/semantic_model/parser.py) | モデルをパースする | Python 呼び出し |
| [src/pickset/tasks.py](../../../../../../src/pickset/tasks.py) | [src/pickset/segment_spec/parser.py](../../../../../../src/pickset/segment_spec/parser.py) | 仕様をパースする | Python 呼び出し |
| [src/pickset/tasks.py](../../../../../../src/pickset/tasks.py) | [src/pickset/compile/resolver.py](../../../../../../src/pickset/compile/resolver.py) | 参照を解決させる | Python 呼び出し |
| [src/pickset/tasks.py](../../../../../../src/pickset/tasks.py) | [src/pickset/compile/planner.py](../../../../../../src/pickset/compile/planner.py) | プランを作らせる | Python 呼び出し |
| [src/pickset/tasks.py](../../../../../../src/pickset/tasks.py) | [src/pickset/compile/renderer.py](../../../../../../src/pickset/compile/renderer.py) | SQL を描画させる | Python 呼び出し |
