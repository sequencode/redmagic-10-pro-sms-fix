#!/usr/bin/env python3
"""SMS forensics: delay and duplicates from mmssms.db, without printing message text.

Delay = receive time (date) minus SMSC timestamp (date_sent / SCTS).
Same sender, same text and an SCTS seen before = the same SMS was delivered
again: the network never got the acknowledgement.

Usage: sms_forensics.py mmssms.db ["YYYY-MM-DD HH:MM"]
With a point in time, delays before and after it are compared.
"""
import collections
import datetime as dt
import hashlib
import sqlite3
import statistics
import sys


def mask(addr):
    addr = addr or "?"
    return addr if not addr.lstrip("+").isdigit() else addr[:4] + "…" + addr[-3:]


def ts(ms):
    return dt.datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S")


def stats(label, rows):
    delays = [(r["date"] - r["date_sent"]) / 1000 for r in rows if r["date_sent"] > 0]
    if not delays:
        print(f"{label:7} no data")
        return
    late = sum(d > 600 for d in delays)
    print(f"{label:7} n={len(delays):4}  median={statistics.median(delays):7.0f}s  "
          f"max={max(delays) / 60:7.1f}min  >10min: {late} ({100 * late / len(delays):.0f}%)")


def main():
    db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    rows = db.execute("select _id, address, date, date_sent, body from sms "
                      "where type = 1 order by date").fetchall()
    groups = collections.defaultdict(list)
    for r in rows:
        groups[(r["address"], hashlib.sha1((r["body"] or "").encode()).hexdigest()[:8])].append(r)

    print(f"Received SMS: {len(rows)}\n\n=== Duplicates (same sender and text) ===")
    found = False
    for (addr, text_hash), copies in groups.items():
        if len(copies) < 2:
            continue
        found = True
        retries = len(copies) - len({r["date_sent"] for r in copies})
        print(f"\n{mask(addr)} text#{text_hash}: {len(copies)}x, "
              f"{retries} with an SCTS seen before (network retry)")
        for r in copies:
            print(f"   id={r['_id']:<5} SCTS={ts(r['date_sent'])}  received={ts(r['date'])}  "
                  f"delay={(r['date'] - r['date_sent']) / 1000:8.0f}s")
    if not found:
        print("none")

    print("\n=== Delay (received - SCTS) ===")
    if len(sys.argv) > 2:
        cut = dt.datetime.strptime(sys.argv[2], "%Y-%m-%d %H:%M").timestamp() * 1000
        stats("before", [r for r in rows if r["date"] < cut])
        stats("after", [r for r in rows if r["date"] >= cut])
    else:
        stats("all", rows)

    print("\n=== raw table (incomplete multi-part SMS, invisible to apps) ===")
    print(db.execute("select count(*) from raw").fetchone()[0], "rows")


if __name__ == "__main__":
    main()
