# WHOOP Coach Trust — a growth work sample

By James Simonelli, July 2026.

A self-directed product exercise: find a real, current problem in the WHOOP app from public member feedback, write a growth strategy for it, and prototype the first buildable piece.

**Product Strategy:** [strategy/WHOOP AI Coach Growth Strategy.pdf](strategy/WHOOP%20AI%20Coach%20Growth%20Strategy.pdf)

**Prototype:** https://jsimo20.github.io/coach-trust-sample/

## Disclaimer

This is an independent product concept created as a job-application work sample. Not affiliated with, authorized by, or endorsed by WHOOP. The prototype is a non-functional mock built for illustration and contains no real member data.

## Problem

WHOOP Coach is WHOOP's flagship AI feature, and members are catching it inventing their health data. A single visible mistake costs trust in the whole product, and members name it as a reason not to renew. This project diagnoses that trust problem from public feedback and proposes a phased fix: first ground Coach answers in the member's real data, then let members tap any cited metric to open the exact screen it came from and verify it, then bring their own data into the chat on request.

## What's here

- **`index.html`** — the interactive prototype (strategy Phase 2): Coach cites the member's recovery, and tapping the figure jumps to the Recovery screen it came from. This is what the hosted link serves.
- **`strategy/`** — the two-page growth strategy: problem, differential diagnosis, target persona, phased tactics, behavioral basis, and a metrics table. Provided as Markdown (renders here in GitHub) and PDF.
- **`research/`** — how the member feedback was collected and aggregated: the data pipeline and the aggregate output that the strategy is built on.

## How the feedback was collected and aggregated

Discovery started from recent r/whoop posts provided at the outset, which surfaced the current problems members were raising. Those problems were then quantified against four public review sources: 1,696 App Store and Google Play reviews (US, GB, CA, AU), 209 BBB complaints, 5,006 Trustpilot reviews of whoop.com, and 3,810 Amazon ratings. Reviews were labeled against a 14-theme growth-funnel taxonomy, then aggregated into theme counts, sentiment splits, and monthly trends. The AI Coach theme surfaced as a high-signal, polarizing trust problem (54 five-star mentions against 75 one- and two-star), which this strategy pursues.

`research/src/` holds the collectors and the labeling and aggregation script. `research/aggregates.json` is the aggregated output (theme counts and distributions only).

**On the raw data:** this repo intentionally does not redistribute the reviews or the r/whoop posts. Those are third-party content and carry usernames, so only the collection code and the aggregate counts are published here. Anyone can regenerate the review dataset by running the collectors.

### Reproduce

```
cd research/src
python collect.py       # App Store reviews via the public iTunes RSS feed
python analyze.py        # theme labeling + aggregates.json
```

`collect.py` (App Store) and `collect_bbb.py` (BBB) are the collectors published here. There is no Reddit collector by design: Reddit's 2026 API policy requires pre-approval and restricts health-related analysis, so r/whoop was read manually rather than mined. The recent posts provided during discovery surfaced the current problems, which were then quantified against the review sources above.

## A note on scope

This is an outside-in analysis built only from public data, with no access to WHOOP's internal metrics. Every target in the strategy's metrics table is inferred from public data and flagged as such; real baselines would replace them on the first internal read.