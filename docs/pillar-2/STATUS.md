# Pillar II — Status

> [2026-12-12 11:30] [@david] Started the Pillar II tracker.

See [Root Status](../../STATUS.md), [Requirements](../pillar-2-verification-escrow.md) and [Implementation Research](implementation-research.md).

| Work | State | Notes / Next Action |
| --- | --- | --- |
| Requirements | Drafted | Nine rules mapped to `CampaignRules` and fixed `ruleKey`s; submission flow, held funds, popular clips check, zonal popularity, suggest clip. Open decisions listed in the requirements. |
| Metrics and scraping research | First pass complete | [Apify actors, official APIs, zonal data](metrics-and-scraping.md). Next: confirm Instagram reel view counts and single-URL latency on real posts. |
| Content checks research | First pass complete | [Transcript, logos, sentiment, safety, cost per audit](content-checks.md). Next: test 10 labelled clips. |
| Held funds and payouts research | First pass complete | [Stripe Connect, alternatives, EMV](escrow-and-payouts.md). Next: check Romanian individual onboarding in Stripe test mode. |
| Contract gaps | Proposed, not applied | Caption input, product name, fixed ruleKeys, 9 rules in the mock, Python parity. Needs team agreement before `contracts/` changes. |
| `apps/api` and `services/ai-worker` implementation | Not started | Audit endpoint, ledger and mock fallback still to build. |

## Activity Log

- [2026-12-12 11:30] [@david] Mapped the handwritten P II sheet against `contracts/`: rules 1.1–1.9 are modelled; missing are a caption input (needed by 1.7 and 1.9), product matching, a fixed ruleKey list, three rule results in `mock-audit.json`, and Python types for `Campaign`, `BlindOffer`, `OrganicLead`.
- [2026-12-12 11:30] [@david] Published three research briefs from documentation only. No provider calls were made and no spend was incurred. Recommended MVP: deterministic checks in code, one transcript, one multimodal call; about $0.003 per 30-second audit at listed prices, unmeasured.
- [2026-12-12 11:30] [@david] Stripe says it does not provide escrow; use "held funds" or "pay on verification" in the product and pitch.
