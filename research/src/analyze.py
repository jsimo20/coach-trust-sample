"""Rule-based funnel/theme classification of the review corpus.

Transparent, reproducible first pass. Multi-label: a review can hit
several themes. An optional LLM refinement pass lives in classify_llm.py.

Usage:
    python analyze.py [--data ../data]
Outputs:
    ../data/labeled.jsonl   (corpus + theme labels)
    ../data/aggregates.json (counts for the dashboard)
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

# Growth-funnel taxonomy. Order matters only for reporting.
THEMES: dict[str, list[str]] = {
    "trial_conversion": [
        r"\bfree trial\b", r"\btrial\b", r"\bfree month\b", r"one month free",
        r"auto.?renew", r"automatically (renew|charg|convert)", r"return label",
        r"return the (device|band|strap)", r"send (it|the device) back",
    ],
    "billing_pricing": [
        r"\bpric(e|ey|ing)\b", r"\bexpensive\b", r"\bsubscription\b", r"\bmembership (fee|cost|price)\b",
        r"\brefund\b", r"\bcharged?\b", r"\brenew(al|ed)?\b", r"\bcost\b", r"rip.?off",
        r"\bmoney\b", r"\bworth (it|the)\b", r"\bpay(ing)? for\b", r"\bupgrade offer\b",
    ],
    "cancellation_churn": [
        r"\bcancel(l?ed|l?ing|lation)?\b", r"\bquit(ting)?\b", r"not renewing",
        r"\bswitch(ed|ing) to\b", r"\bleaving\b", r"\bgoodbye\b", r"done with whoop",
        r"no longer (use|wear|a member)",
    ],
    "onboarding_setup": [
        r"\bset.?up\b", r"\bpair(ing)?\b", r"\bcalibrat", r"\bfirst (week|month|few days)\b",
        r"\bgetting started\b", r"\bonboarding\b", r"\bnew (member|user)\b", r"\bjust (got|started)\b",
        r"\bactivat(e|ion)\b", r"baseline",
    ],
    "acquisition_consideration": [
        r"\boura\b", r"\bapple watch\b", r"\bgarmin\b", r"\bfitbit\b", r"\bring\b.*\bcompar",
        r"\bcompar(ed|ing|ison)\b", r"\bthinking about\b", r"\brecommend(ed)? (it|whoop|this)\b",
        r"\breferr(al|ed)\b", r"\bheard about\b", r"\bpodcast\b", r"\binfluencer\b",
    ],
    "engagement_mechanics": [
        r"\bnotification", r"\bstreak", r"\bbadge", r"\bcommunit(y|ies)\b", r"\bteams?\b.*\bjoin",
        r"\bgroups?\b", r"\bchalleng(e|es)\b", r"\bleaderboard", r"\bgamif", r"\bnudg",
        r"\bcheck.?in", r"\bengagement\b",
    ],
    "accuracy_trust": [
        r"\baccurac(y|ate)\b", r"\binaccurate\b", r"\bwrong\b", r"\boff by\b", r"\bmisread",
        r"sleep (is|was|data)? ?(wrong|off|inaccurate)", r"\bheart rate\b.*(wrong|off|spike|inaccurate)",
        r"\bdoesn'?t (track|detect|register)\b", r"\bmissed (my|the|a)\b", r"\bawake time\b",
        r"\bfalse\b", r"\bcalibration\b",
    ],
    "hardware": [
        r"\bbattery\b", r"\bcharg(er|ing|e)\b", r"\bstrap\b", r"\bband\b", r"\bsensor\b",
        r"\bdevice\b.*(broke|dead|failed|stopped)", r"\bwater ?proof", r"\bclasp\b", r"\b5\.0\b", r"\bmg\b",
    ],
    "app_ux": [
        r"\bapp (is|was|feels|keeps|crash)", r"\bcrash(es|ed|ing)?\b", r"\bbug(s|gy)?\b", r"\bglitch",
        r"\bui\b", r"\bux\b", r"\binterface\b", r"\bnavigat", r"\bconfusing\b", r"\bintuitive\b",
        r"\bslow\b", r"\bfreez(e|es|ing)\b", r"\blog ?in\b", r"\bsync(ing)?\b",
    ],
    "support": [
        r"\bcustomer (service|support|care)\b", r"\bsupport (team|ticket|request)\b",
        r"\bno (response|reply)\b", r"\bwarranty\b", r"\bemail(ed)? (them|support)\b",
    ],
    "internationalization": [
        r"\b(arabic|chinese|japanese|korean|hindi|turkish|thai|polish|hebrew|russian) (language|version|support)\b",
        r"\blanguage (option|support)\b", r"\btranslat", r"\bmy country\b", r"\bship(ping)? to\b",
    ],
    "ai_coach": [
        r"\bwhoop coach\b", r"\bai\b", r"\bcoach(ing)?\b", r"\bmy memory\b", r"\bcheck.?ins?\b",
        r"\bgpt\b", r"\bchatbot\b",
    ],
    "healthspan_longevity": [
        r"\bhealthspan\b", r"\bwhoop age\b", r"\bpace of aging\b", r"\blongevity\b",
        r"\bblood pressure\b", r"\becg\b", r"\bekg\b", r"\bafib\b", r"\bmenopause\b",
        r"\bhormonal\b", r"\bmedical\b", r"\bdoctor\b", r"\bphysician\b",
    ],
    "womens_health": [
        r"\bmenopaus", r"\bhormonal\b", r"\bcycle\b", r"\bpregnan", r"\bwomen\b", r"\bfemale\b",
    ],
}

COMPILED = {t: [re.compile(p, re.IGNORECASE) for p in pats] for t, pats in THEMES.items()}


def label_review(text: str) -> list[str]:
    hits = []
    for theme, pats in COMPILED.items():
        if any(p.search(text) for p in pats):
            hits.append(theme)
    return hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="../data")
    args = ap.parse_args()
    data = Path(args.data)

    rows = [json.loads(l) for l in (data / "corpus.jsonl").open(encoding="utf-8")]
    for r in rows:
        r["themes"] = label_review(f"{r['title']} {r['text']}")

    with (data / "labeled.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    # aggregates for dashboard
    theme_counts = Counter()
    theme_by_rating = defaultdict(Counter)
    theme_by_month = defaultdict(Counter)
    rating_by_month = defaultdict(list)
    for r in rows:
        month = r["date"][:7]
        rating_by_month[month].append(r["rating"])
        for t in r["themes"]:
            theme_counts[t] += 1
            theme_by_rating[t][r["rating"]] += 1
            theme_by_month[t][month] += 1

    negative_share = {
        t: round(sum(c for rt, c in by_r.items() if rt <= 2) / sum(by_r.values()), 3)
        for t, by_r in theme_by_rating.items()
    }

    aggregates = {
        "n_reviews": len(rows),
        "sources": dict(Counter(r["source"] for r in rows)),
        "ratings": dict(sorted(Counter(r["rating"] for r in rows).items())),
        "theme_counts": dict(theme_counts.most_common()),
        "theme_negative_share": negative_share,
        "theme_by_rating": {t: dict(sorted(c.items())) for t, c in theme_by_rating.items()},
        "theme_by_month": {t: dict(sorted(c.items())) for t, c in theme_by_month.items()},
        "avg_rating_by_month": {
            m: round(sum(v) / len(v), 2) for m, v in sorted(rating_by_month.items()) if len(v) >= 5
        },
    }
    (data / "aggregates.json").write_text(json.dumps(aggregates, indent=2), encoding="utf-8")
    print(f"labeled {len(rows)} reviews")
    print("top themes:", theme_counts.most_common(8))


if __name__ == "__main__":
    main()
