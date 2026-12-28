---
type: C4 Container
title: pickset コンパイラ
status: stable
groma:
  id: pickset-pickset
  parent: pickset
  technology: Python, sqlglot, pydantic, Click
---

CLI・タスク・コア・入出力の4層からなる。コアは `semantic_model/`・`segment_spec/`・`compile/` の3パッケージに分かれる。
