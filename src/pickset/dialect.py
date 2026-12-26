"""sqlglot に渡す SQL の dialect。入力の式を調べる側と、SQL を出力する側の両方がここから読む。

0.0.1 では ANSI（sqlglot の `dialect=""`）だけを扱う。同じ入力から同じ SQL を出すため、外から変える手段は設けない。
"""

DIALECT = ""
