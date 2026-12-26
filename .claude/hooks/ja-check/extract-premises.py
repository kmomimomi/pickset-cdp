#!/usr/bin/env python3
"""変更された Markdown から「前提」表を抜き出す。

出力は JSON。
  strength_ng: 保証の強度が 4 値のいずれでもない行の指摘（決定的に判定できる）
  table:       出典照合にかける行（Markdown の表として整形済み）
  sources:     出典として名前が挙がった Markdown のパス
"""
import json
import os
import re
import sys

STRENGTHS = ["検査で保証される", "検証しないと明記されている", "未検査", "静的検査は不可能"]
# 出典が無いことを明示している行は照合しない
NO_SOURCE = ["─", "—", "-", "どの文書にも書かれていない", "本セッション", "Resolution"]
MAX_SOURCES = 3
MAX_SOURCE_LINES = 400


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return re.fullmatch(r"[|\s:-]+", line.strip()) is not None


def tables(lines):
    """連続する | 行をひとかたまりの表として返す。"""
    block = []
    for line in lines:
        if line.lstrip().startswith("|"):
            block.append(line)
        else:
            if block:
                yield block
            block = []
    if block:
        yield block


def main():
    strength_ng = []
    rows = []
    sources = []

    for path in sys.argv[1:]:
        try:
            lines = open(path, encoding="utf-8").read().splitlines()
        except OSError:
            continue

        for block in tables(lines):
            if len(block) < 3:
                continue
            header = cells(block[0])
            if not any("主張" in h for h in header):
                continue
            if not any("出典" in h for h in header):
                continue

            i_claim = next(i for i, h in enumerate(header) if "主張" in h)
            i_src = next(i for i, h in enumerate(header) if "出典" in h)
            i_str = next(
                (i for i, h in enumerate(header) if "保証" in h or "強度" in h),
                len(header) - 1,
            )

            for line in block[1:]:
                if is_separator(line):
                    continue
                c = cells(line)
                if len(c) <= max(i_claim, i_src, i_str):
                    continue
                claim, src, strength = c[i_claim], c[i_src], c[i_str]
                if not claim:
                    continue

                if not any(s in strength for s in STRENGTHS):
                    strength_ng.append(
                        f"{path}: 「{claim}」の保証の強度が「{strength}」。"
                        f"premises.md が定める 4 値（{' / '.join(STRENGTHS)}）のいずれかを含めること"
                    )

                if any(n in src for n in NO_SOURCE):
                    continue

                found = re.findall(r"[A-Za-z0-9_./-]+\.md", src)
                if not found:
                    continue
                rows.append(f"| {claim} | {src} |")
                base = os.path.dirname(path)
                for name in found:
                    for cand in (os.path.normpath(os.path.join(base, name)), name):
                        if os.path.isfile(cand) and cand not in sources:
                            sources.append(cand)
                            break

    table = ""
    if rows:
        table = "| 主張 | 出典 |\n| --- | --- |\n" + "\n".join(rows)

    body = []
    for s in sources[:MAX_SOURCES]:
        try:
            text = "\n".join(open(s, encoding="utf-8").read().splitlines()[:MAX_SOURCE_LINES])
        except OSError:
            continue
        body.append(f"===== {s} =====\n{text}")

    json.dump(
        {"strength_ng": strength_ng, "table": table, "sources": "\n\n".join(body)},
        sys.stdout,
        ensure_ascii=False,
    )


if __name__ == "__main__":
    main()
