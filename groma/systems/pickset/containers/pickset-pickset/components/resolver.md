---
type: C4 Component
title: resolver
status: stable
groma:
  id: resolver
  parent: pickset-pickset
  code:
    - scanner: python
      file: src/pickset/compile/resolver.py
description: 仕様を semantic model と突き合わせて解決する。
---

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [src/pickset/compile/resolver.py](../../../../../../src/pickset/compile/resolver.py) | [src/pickset/semantic_model/reach_graph.py](../../../../../../src/pickset/semantic_model/reach_graph.py) | 経路を調べる | Python 呼び出し |
