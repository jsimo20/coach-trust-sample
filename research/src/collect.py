"""Collect public WHOOP App Store reviews via the iTunes RSS feed.

Usage:
    python collect.py [--countries us,gb,ca,au] [--pages 10] [--out ../data]

Notes:
    - The RSS feed exposes up to 10 pages x 50 = ~500 most recent reviews
      per storefront. This is a *recent-reviews* sample, not all-time.
    - Public reviews skew negative vs. the overall member base (selection
      bias); every downstream analysis states this explicitly.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

APP_ID = "933944389"  # WHOOP: https://apps.apple.com/us/app/whoop/id933944389
FEED = (
    "https://itunes.apple.com/{cc}/rss/customerreviews/"
    "page={page}/id={app_id}/sortby=mostrecent/json"
)
UA = "Mozilla/5.0 (research; personal project; contact jsimonelli16@gmail.com)"


def fetch_page(cc: str, page: int) -> dict | None:
    url = FEED.format(cc=cc, page=page, app_id=APP_ID)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - collector logs and moves on
        print(f"  [warn] {cc} p{page}: {exc}")
        return None


def parse_entries(payload: dict, cc: str) -> list[dict]:
    entries = payload.get("feed", {}).get("entry", [])
    if isinstance(entries, dict):  # single-entry pages arrive as a dict
        entries = [entries]
    rows = []
    for e in entries:
        try:
            rows.append(
                {
                    "review_id": e["id"]["label"],
                    "country": cc,
                    "date": e["updated"]["label"],
                    "rating": int(e["im:rating"]["label"]),
                    "app_version": e.get("im:version", {}).get("label", ""),
                    "title": e.get("title", {}).get("label", ""),
                    "text": e.get("content", {}).get("label", ""),
                    "author": e.get("author", {}).get("name", {}).get("label", ""),
                    "vote_count": int(e.get("im:voteCount", {}).get("label", "0")),
                }
            )
        except (KeyError, ValueError) as exc:
            print(f"  [warn] skipping malformed entry: {exc}")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--countries", default="us,gb,ca,au")
    ap.add_argument("--pages", type=int, default=10)
    ap.add_argument("--out", default="../data")
    args = ap.parse_args()

    out = Path(args.out)
    (out / "raw").mkdir(parents=True, exist_ok=True)

    seen: set[str] = set()
    all_rows: list[dict] = []
    for cc in args.countries.split(","):
        cc = cc.strip()
        for page in range(1, args.pages + 1):
            payload = fetch_page(cc, page)
            if payload is None:
                break
            raw_path = out / "raw" / f"{cc}_p{page}.json"
            raw_path.write_text(json.dumps(payload), encoding="utf-8")
            rows = parse_entries(payload, cc)
            if not rows:
                print(f"  {cc} p{page}: empty — stopping this storefront")
                break
            fresh = [r for r in rows if r["review_id"] not in seen]
            seen.update(r["review_id"] for r in fresh)
            all_rows.extend(fresh)
            print(f"  {cc} p{page}: +{len(fresh)} (total {len(all_rows)})")
            time.sleep(0.5)  # be polite

    all_rows.sort(key=lambda r: r["date"], reverse=True)
    dest = out / "reviews.jsonl"
    with dest.open("w", encoding="utf-8") as fh:
        for r in all_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\nWrote {len(all_rows)} unique reviews -> {dest}")


if __name__ == "__main__":
    main()
