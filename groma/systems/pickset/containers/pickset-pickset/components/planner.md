---
type: C4 Component
title: planner
status: stable
groma:
  id: planner
  parent: pickset-pickset
  code:
    - scanner: python
      file: src/pickset/compile/planner.py
description: 解決済みのセグメントから論理プランを作る。
---

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [src/pickset/compile/planner.py](../../../../../../src/pickset/compile/planner.py) | [src/pickset/compile/exists_boundaries.py](../../../../../../src/pickset/compile/exists_boundaries.py) | EXISTS の境界を置く | Python 呼び出し |
