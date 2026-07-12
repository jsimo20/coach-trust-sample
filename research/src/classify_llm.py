"""Optional LLM refinement pass over the rule-based labels.

Uses Claude Haiku to (1) validate/correct theme labels, (2) extract the
specific pain point or delight moment in <=12 words, (3) tag persona
signals. Costs roughly ~$1 for the full corpus at Haiku pricing.

Requires: pip install anthropic; ANTHROPIC_API_KEY in env (never hardcode).
Usage:
    python classify_llm.py [--data ../data] [--limit 0] [--model claude-haiku-4-5-20251001]
Output:
    ../data/labeled_llm.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from anthropic import Anthropic

_BOM = chr(0xFEFF)  # defensive: pasted env vars can carry BOMs

THEMES = [
    "trial_conversion", "billing_pricing", "cancellation_churn", "onboarding_setup",
    "acquisition_consideration", "engagement_mechanics", "accuracy_trust", "hardware",
    "app_ux", "support", "internationalization", "ai_coach", "healthspan_longevity",
    "womens_health", "praise_generic",
]

SYSTEM = f"""You label public app reviews of WHOOP (fitness wearable, subscription) for a growth-funnel analysis.
Return STRICT JSON: {{"themes": [...], "gist": "<=12 words", "persona": "athlete|healthspan|womens_health|medical|parent|senior|unknown", "funnel_stage": "consideration|trial|onboarding|active|renewal|churned|unknown"}}
Valid themes: {", ".join(THEMES)}. Choose 1-3 themes. "gist" = the specific pain point or delight moment in the reviewer's terms, not a summary of sentiment."""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="../data")
    ap.add_argument("--limit", type=int, default=0, help="0 = all")
    ap.add_argument("--model", default="claude-haiku-4-5-20251001")
    args = ap.parse_args()

    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip().replace(_BOM, "")
    if not api_key:
        raise SystemExit("Set ANTHROPIC_API_KEY first (never hardcode it).")
    client = Anthropic(api_key=api_key)

    data = Path(args.data)
    rows = [json.loads(l) for l in (data / "labeled.jsonl").open(encoding="utf-8")]
    if args.limit:
        rows = rows[: args.limit]

    out_path = data / "labeled_llm.jsonl"
    done_ids = set()
    if out_path.exists():  # resumable
        done_ids = {json.loads(l)["review_id"] for l in out_path.open(encoding="utf-8")}

    with out_path.open("a", encoding="utf-8") as out:
        for i, r in enumerate(rows):
            if r["review_id"] in done_ids:
                continue
            msg = client.messages.create(
                model=args.model,
                max_tokens=200,
                system=SYSTEM,  # static system prompt -> prompt-cache friendly
                messages=[{
                    "role": "user",
                    "content": f"[{r['rating']}星 {r['date'][:10]} {r['source']}] {r['title']}\n{r['text'][:1500]}",
                }],
            )
            try:
                verdict = json.loads(msg.content[0].text)
            except (json.JSONDecodeError, IndexError):
                verdict = {"themes": r["themes"], "gist": "", "persona": "unknown", "funnel_stage": "unknown"}
            out.write(json.dumps({**r, "llm": verdict}, ensure_ascii=False) + "\n")
            if i % 100 == 0:
                print(f"{i}/{len(rows)}")
    print(f"done -> {out_path}")


if __name__ == "__main__":
    main()
