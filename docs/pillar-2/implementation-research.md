# Implementing Pillar II

> [2026-12-12 11:28] [@david] First pass. Prices checked December 12, 2026. [Requirements](../pillar-2-verification-escrow.md) · [Status and handoff](STATUS.md)

Start with one uploaded `.mp4`, its caption and the campaign's rules, and return one `AuditScorecard`. Run the deterministic rules in code, take the transcript from a speech-to-text provider, and ask one multimodal model call for logos, sentiment, disclosure and safety as structured JSON. Fetch post metrics separately and cache them. Keep every provider and model in configuration.

## Audit pipeline

| Step | Rules | Implementation | Details |
| --- | --- | --- | --- |
| Probe the file | 1.8 | `ffprobe` duration; sample frames with FFmpeg (for example 1 per second, capped) | [Content checks](content-checks.md#duration-rule-18) |
| Read the caption | 1.7, 1.9 | Hashtag and disclosure-tag match in code; caption included in the safety and sentiment check | [Content checks](content-checks.md) |
| Transcript | 1.2, 1.4, 1.6 | Word timestamps; fuzzy match for phrase, brand name and disclosure | [Content checks](content-checks.md#transcript-with-word-timestamps-rules-12-14-16) |
| Multimodal check | 1.3, 1.5, 1.6, 1.7 | Frames + transcript + caption + rules in, JSON out: `LogoDetection[]` (0–1000 boxes), sentiment with reason, disclosure, safety findings | [Content checks](content-checks.md#logo-and-product-placement-rule-13) |
| Metrics | 1.1 | Public post metrics via a scraper, or entered for an upload; ratio and `fraudSuspected` in code | [Metrics and scraping](metrics-and-scraping.md) |
| Decide and pay | — | All required rules pass → `VERIFIED`, ledger releases the payout minus commission | [Held funds and payouts](escrow-and-payouts.md) |

Each step writes one `RuleCheckResult` with evidence a reviewer can check: matched words and timestamps, a frame and box, the measured ratio. A failed provider call marks the rule as not checked rather than passed.

## Three implementation paths

| Path | Best use | Cost per 30 s audit and tradeoff |
| --- | --- | --- |
| Mock-first | Stage demo and frontend work. Deterministic `mock-audit.json`-style scorecards per demo clip, selected by `MOCK_AI=true`. | $0. Shows the flow, proves nothing about accuracy. |
| Transcript + one multimodal call | Recommended MVP. Text moderation on transcript and caption for free. | About **$0.003** at Flash-Lite-class list prices. Boxes and safety findings are model output and need evidence frames. [Breakdown](content-checks.md#cost-per-30-second-audit) |
| Dedicated classifiers added | When brands need auditable safety and logo evidence: a visual hate-symbol classifier on frames, a logo API for catalogued brands. | About **$0.04–0.22** depending on providers. More integrations to run. |

Scraping adds about **$0.002 per post** at Apify's listed $1.70–2.70 per 1,000 results. Payouts later add Stripe's 0.25% + 1.50 lei per payout and 10 lei per active connected account per month. [Payouts](escrow-and-payouts.md#stripe-connect)

## Research leads by requirement

| Requirement | First approach | Question for the next investigator |
| --- | --- | --- |
| 1.1 Metrics and ratio | Apify single-URL scrapers; cached results on stage | What is a sensible ratio floor per platform, and how many days after posting should it be measured? |
| 1.2 Spoken phrase | Fuzzy match on word-timestamped transcript | Does the phrase survive background music in Romanian? |
| 1.3 Logo and product | Frame-level open-vocabulary detection, shared with Pillar I's sponsor detector | Recall at 2% screen area on cans, shirts and LED screens? Can a reference image find the product? |
| 1.4 Brand mentions | Count in transcript with spelling variants | How often does transcription split or misspell brand names? |
| 1.5 Sentiment | Field in the multimodal call | Do reviewers agree with the label on sarcastic clips? |
| 1.6 Disclosure | Spoken phrase or `#ad`/partnership tag in caption | Which disclosure forms should count? Follow Romanian advertising guidance. |
| 1.7 Brand safety | Text moderation on transcript and caption; prompted visual check; optional visual classifier | Does the prompted check catch symbols in frames that text moderation misses? |
| 1.8 Duration | `ffprobe` | — |
| 1.9 Hashtags | Case-insensitive match in caption | Accept hashtags in the first comment? |
| Popular clips check | Hashtag or search scraping, then the same audit | How many posts per Pro check, and how fresh? |
| Zonal popularity | Creator city as a labelled proxy; Instagram `follower_demographics` after OAuth | Do enough creators connect Instagram to make ranking by audience city useful? |

## First comparison on real clips

1. Collect 10 authorised influencer clips with captions: some that pass, some that miss a phrase, logo, hashtag or disclosure. Label each rule by hand before running anything.
2. Run the recommended path and record per-rule agreement with the labels, latency and actual cost.
3. Count false passes separately from false rejections. A false pass pays out for a bad video; a false rejection makes an influencer resubmit.
