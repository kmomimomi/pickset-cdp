---
type: C4 Component
title: renderer
status: stable
groma:
  id: renderer
  parent: pickset-pickset
  code:
    - scanner: python
      file: src/pickset/compile/renderer.py
description: 論理プランを SQL に描画する。
---

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [src/pickset/compile/renderer.py](../../../../../../src/pickset/compile/renderer.py) | [src/pickset/compile/identifiers.py](../../../../../../src/pickset/compile/identifiers.py) | 識別子を作らせる | Python 呼び出し |
| [src/pickset/compile/renderer.py](../../../../../../src/pickset/compile/renderer.py) | [src/pickset/compile/sql_builder.py](../../../../../../src/pickset/compile/sql_builder.py) | 式を組み立てさせる | Python 呼び出し |
