#!/usr/bin/env python3
import fcntl
import re
import sys
from datetime import datetime
from pathlib import Path

BATCH = 10
BACKLOG = Path(__file__).resolve().parent.parent
OUT = BACKLOG / "rule-review"
LEDGER = OUT / "counted.tsv"
NOTICES = OUT / "notices.md"
TASK_DIRS = ("tasks", "completed", "archive/tasks")


def done_ids():
    ids = []
    for directory in TASK_DIRS:
        for path in (BACKLOG / directory).glob("*.md"):
            front = re.match(r"---\n(.*?)\n---", path.read_text(encoding="utf-8"), re.S)
            if not front:
                continue
            task_id = re.search(r"^id: *['\"]?([^'\"\n]+)", front[1], re.M)
            status = re.search(r"^status: *['\"]?Done['\"]? *$", front[1], re.M)
            if task_id and status:
                ids.append(task_id[1].strip())
    return sorted(set(ids), key=lambda i: [int(n) for n in re.findall(r"\d+", i)])


def append(path, text):
    with path.open("a", encoding="utf-8") as f:
        f.write(text)


def main():
    OUT.mkdir(exist_ok=True)
    with open(__file__) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        now = datetime.now().astimezone().isoformat(timespec="seconds")

        if "--init" in sys.argv:
            if LEDGER.exists():
                sys.exit(f"{LEDGER} は作成済みです")
            append(LEDGER, "".join(f"{i}\tbaseline\t{now}\n" for i in done_ids()))
            return

        if not LEDGER.exists():
            sys.exit(f"{LEDGER} がありません。git で復元するか --init を実行してください")

        rows = [line.split("\t") for line in LEDGER.read_text(encoding="utf-8").splitlines()]
        known = {row[0] for row in rows}
        counted = [row[0] for row in rows if row[1] == "counted"]
        new = [i for i in done_ids() if i not in known]
        if not new:
            return
        counted += new

        notices = NOTICES.read_text(encoding="utf-8") if NOTICES.exists() else ""
        for n in range(1, len(counted) // BATCH + 1):
            title = f"## ルール棚卸し 第{n}回"
            if f"{title}\n" in notices:
                continue
            tickets = ", ".join(counted[(n - 1) * BATCH : n * BATCH])
            append(NOTICES, f"{title}\n\n- [ ] 未対応\n- 発火: {now}\n- 対象: {tickets}\n\n")
            print(f"ルール棚卸しの時期です（第{n}回）: {NOTICES}")

        append(LEDGER, "".join(f"{i}\tcounted\t{now}\n" for i in new))


if __name__ == "__main__":
    main()
