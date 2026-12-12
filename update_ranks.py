"""Fetch EDHREC's commander popularity ranking and write edhrec_ranks.csv.

Columns: key, rank, name, decks
  key = commander name lowercased with everything except a-z and 0-9 removed,
        so "Rakdos, The Muscle" and "Rakdos, the Muscle" both become "rakdosthemuscle".
Double-faced commanders get a row for the full name and one for the front face.
"""
import csv
import json
import re
import time
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

BASE = "https://json.edhrec.com/pages/"
FIRST = "commanders/year.json"  # past-2-years list, same as edhrec.com/commanders
OUT = "edhrec_ranks.csv"


def get(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0 (rank-sheet-updater)"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def main():
    first = get(FIRST)
    cl = first["container"]["json_dict"]["cardlists"][0]
    cards = list(cl.get("cardviews", []))
    more = cl.get("more") or first.get("more")
    while more:
        page = get(more)
        cards.extend(page.get("cardviews", []))
        more = page.get("more")
        time.sleep(0.3)

    if len(cards) < 1000:
        raise SystemExit(f"Only got {len(cards)} commanders - EDHREC format may have changed; not overwriting CSV.")

    rows, seen = [], set()
    for c in cards:
        name = c.get("name", "").strip()
        if not name:
            continue
        variants = [name]
        if " // " in name:
            variants.append(name.split(" // ")[0])
        for v in variants:
            k = key(v)
            if k and k not in seen:  # list is in rank order, so first hit is the best rank
                seen.add(k)
                rows.append([k, c.get("rank"), name, c.get("num_decks")])

    # Timestamp row (Denver time) so the sheet can show when this file was built.
    # Its key can never collide with a commander, since real keys are only a-z/0-9.
    stamp = datetime.now(ZoneInfo("America/Denver")).strftime("%Y-%m-%d %H:%M:%S")

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["key", "rank", "name", "decks"])
        w.writerow(["__updated__", stamp, "CSV last updated (Denver time)", len(cards)])
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows from {len(cards)} commanders")


if __name__ == "__main__":
    main()
