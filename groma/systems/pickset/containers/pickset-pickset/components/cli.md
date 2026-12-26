---
type: C4 Component
title: CLI
status: stable
groma:
  id: cli
  parent: pickset-pickset
  code:
    - scanner: python
      file: src/pickset/cli.py
description: '`pickset compile` の引数を解釈し、結果を出力する。'
---

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [src/pickset/cli.py](../../../../../../src/pickset/cli.py) | [src/pickset/yaml_loader.py](../../../../../../src/pickset/yaml_loader.py) | YAML を読ませる | Python 呼び出し |
| [src/pickset/cli.py](../../../../../../src/pickset/cli.py) | [src/pickset/tasks.py](../../../../../../src/pickset/tasks.py) | compile を呼ぶ | Python 呼び出し |
