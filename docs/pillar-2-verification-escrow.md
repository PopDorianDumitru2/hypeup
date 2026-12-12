# Pillar II — Clip verification, anti-fraud and escrow

> [2026-12-12 10:59] [@david] First draft from the handwritten P II sheet, the whiteboard and the pillar summary. Open decisions are listed at the end.
> [2026-12-12 11:30] [@david] Linked the Pillar II research folder; aligned EMV and held-funds wording with it.

See the [implementation research](pillar-2/implementation-research.md) and [Pillar II status tracker](pillar-2/STATUS.md). Research briefs: [metrics and scraping](pillar-2/metrics-and-scraping.md) · [content checks](pillar-2/content-checks.md) · [held funds and payouts](pillar-2/escrow-and-payouts.md).

An influencer submits a clip to a campaign. HYPEUP checks it against the brand's rules and, when every required rule passes, releases that video's payout from escrow. The result is one `AuditScorecard` (`contracts/types.ts`, `contracts/schemas.py`).

AI steps are described by capability (vision, transcript, sentiment, safety). The provider and model are configuration, not requirements.

## Hackathon MVP scope

1. **Brands define rules per campaign** (`CampaignRules`). Each rule produces exactly one `RuleCheckResult` with a fixed `ruleKey`:

   | # | Rule (P II sheet) | `ruleKey` | `CampaignRules` fields | How it is checked |
   | --- | --- | --- | --- | --- |
   | 1.1 | Views, likes, comments and the likes+comments / views ratio | `metrics_views` | `minViews`, `minEngagementRatio` | Post metrics (scraped for a URL, entered or mocked for an upload). Ratio below the floor sets `fraudSuspected`. Code, not AI. |
   | 1.2 | A required phrase is said in the clip | `spoken_phrase` | `requiredSpokenPhrase` | Fuzzy match in the timestamped transcript (Romanian and English). |
   | 1.3 | Product placement: brand logo visible, try to match the product | `logo_visibility` | `requireLogoVisibility`, `minLogoAreaPct`, *proposed* `targetProductName` | Vision on sampled frames returns `LogoDetection` boxes (0..1000) and screen area. Product match is best effort. |
   | 1.4 | Brand mentioned at least n times | `brand_mentions` | `targetBrandName`, `minBrandMentions` | Count in transcript, with timestamps as evidence. |
   | 1.5 | Sentiment analysis | `sentiment` | `requirePositiveSentiment` | Transcript + caption sentiment toward the brand. |
   | 1.6 | Influencer says the video is for the campaign | `disclosure` | `requireCampaignDisclosure` | Spoken disclosure in transcript or `#ad` / partnership tag in caption. |
   | 1.7 | No racism, nazi symbols or hate, in the video **and the description** | `brand_safety` | `blockHateSpeech`, `bannedCompetitors` | Safety check over transcript, frames and caption. Competitor logos also fail this rule. |
   | 1.8 | Clip duration | `duration` | `minDurationSec`, `maxDurationSec` | `ffprobe`. Code, not AI. |
   | 1.9 | Tags / hashtags | `hashtags` | `requiredHashtags` | Case-insensitive match in caption. Code, not AI. |

   Deterministic rules (1.1, 1.8, 1.9) run in code so they never depend on a model. A rule the brand leaves unset is reported as passed with evidence `"not required"`.

2. **Submission flow.** The influencer uploads an `.mp4` (or pastes a TikTok/Instagram post URL) to a campaign, with the post caption. Status moves `PENDING → AUDITING → VERIFIED | REJECTED`. The scorecard shows every rule, its evidence and the audited frames. A rejected submission lists the failed rules and can be resubmitted. Uploading a file must always work for the stage demo.

3. **Held funds and payout (simulated).** Creating a campaign funds escrow with its budget (P III). A `VERIFIED` submission releases `payoutPerVideoEur` minus the platform commission and lowers `escrowRemainingEur`. No real money moves. Call it "held funds" or "pay on verification" in the product: payment providers reserve "escrow" for a legal arrangement they don't offer ([why](pillar-2/escrow-and-payouts.md#naming-avoid-escrow)).

4. **Earned media value.** Each scorecard shows `emvEur` from one documented formula, shown next to the number: `views / 1000 × CPM + likes × $0.10 + comments × $1.00` (CPM $6 TikTok, $9 Instagram) ([source and caveats](pillar-2/escrow-and-payouts.md#earned-media-value)).

5. **Popular clips check (Pro feature, limited).** Pull popular existing posts that mention the brand or campaign hashtag, run the same rules, and list them as `OrganicLead`s: creators who already promoted the brand and could be invited. Limit the number of checks per plan. Use cached scraped results for the demo.

6. **Zonal popularity, best effort.** Influencer profiles carry a zone (city) and audience numbers. The demo uses seeded or scraped public data; ranking by zone feeds P III suggestions.

7. **Suggest a clip.** An influencer without footage can request event clips produced by Pillar I (`EventClip`) for the campaign's event, then post and submit one.

## Guardrails (out of MVP scope)

- No real Instagram/TikTok OAuth (see `AGENTS.md`). Profile and metrics data are seeded or scraped from public pages.
- No detailed fraud detection beyond the engagement-ratio floor.
- No real payments or payment provider.
- No custom detector training. Logos are found zero-shot.

## Post-hackathon roadmap

- Instagram OAuth first, then TikTok, to read verified metrics and audience by region.
- Detailed fraud detection (follower quality, view velocity, comment patterns).
- Product matching from a reference image.
- Re-check metrics after N days before releasing payout.
- Real held funds through a licensed provider (Stripe Connect separate charges and transfers is the first candidate).

## Open decisions

- Platform commission percentage and which checks count as Pro.
- Does every rule block payout, or can brands mark some as advisory?
- How many days after posting are metrics measured (views on day 0 are near zero)?
- Do we accept a raw upload without a public post URL for payout, or only for preview?
