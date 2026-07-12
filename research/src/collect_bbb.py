"""Collect WHOOP complaints from BBB's public consumer-protection database.

BBB pages are server-rendered public records (PII already redacted by BBB).
We fetch politely (0.6s delay), store complaint text only, and strip any
residual sign-off names. Complaints are all-negative by construction —
downstream analysis treats them as a separate lens, never mixed into
rating-based stats.

Usage: python collect_bbb.py [--pages 21] [--out ../data/bbb_complaints.jsonl]
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup

BASE = ("https://www.bbb.org/us/ma/boston/profile/health-products/"
        "whoop-inc-0021-504984/complaints?page={page}")
UA = "Mozilla/5.0 (research; personal project; contact jsimonelli16@gmail.com)"

LEGEND = re.compile(
    r"(Resolved:|Unresolved:|Answered:|Unanswered:|Unpursuable:).*?(?=\n\n|\Z)",
    re.S,
)


def fetch(page: int) -> str:
    req = urllib.request.Request(BASE.format(page=page), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text("\n")
    rows = []
    # complaint blocks: "Initial Complaint" ... Date/Type/Status ... body ... "Business Response"
    chunks = re.split(r"Initial Complaint", text)[1:]
    for ch in chunks:
        date = re.search(r"Date:\s*([0-9/]+)", ch)
        ctype = re.search(r"Type:\s*([A-Za-z &/]+?)\s*\n", ch)
        status = re.search(r"Status:\s*\n*\**\s*(Resolved|Unresolved|Answered|Unanswered|Unpursuable)", ch)
        body_m = re.search(
            r"Unpursuable:\s*\nBBB is unable to locate the business\.\s*\n(.*?)(?:####|Business Response|Customer Answer|Initial Complaint|\Z)",
            ch, re.S,
        )
        body = body_m.group(1).strip() if body_m else ""
        body = LEGEND.sub("", body).strip()
        body = re.sub(r"\s+", " ", body)[:2000]
        if not (date and body):
            continue
        m, d, y = date.group(1).split("/")
        rows.append({
            "review_id": f"bbb_{y}{m}{d}_{abs(hash(body)) % 10**8}",
            "country": "us",
            "date": f"{y}-{m}-{d}T00:00:00",
            "rating": None,  # complaints have no star rating
            "app_version": "",
            "title": (ctype.group(1).strip() if ctype else "Complaint"),
            "text": body,
            "author": "",
            "vote_count": 0,
            "source": "bbb_complaint",
            "complaint_type": ctype.group(1).strip() if ctype else "",
            "status": status.group(1) if status else "",
        })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=21)
    ap.add_argument("--out", default="../data/bbb_complaints.jsonl")
    args = ap.parse_args()

    all_rows, seen = [], set()
    for p in range(1, args.pages + 1):
        try:
            html = fetch(p)
        except Exception as exc:  # noqa: BLE001
            print(f"  p{p} failed: {exc}")
            break
        got = parse(html)
        fresh = [r for r in got if r["review_id"] not in seen]
        seen.update(r["review_id"] for r in fresh)
        all_rows.extend(fresh)
        print(f"  p{p}: +{len(fresh)} (total {len(all_rows)})")
        if not got:
            break
        time.sleep(0.6)

    out = Path(args.out)
    with out.open("w", encoding="utf-8") as fh:
        for r in sorted(all_rows, key=lambda r: r["date"], reverse=True):
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\nWrote {len(all_rows)} complaints -> {out}")


if __name__ == "__main__":
    main()
