# Post metrics, captions and creator data

> [2026-12-12 11:20] [@david] Research snapshot. Prices checked December 12, 2026. [P2 requirements](../pillar-2-verification-escrow.md) · [Implementation research](implementation-research.md) · [Status](STATUS.md)

Rule 1.1 needs views, likes and comments for a public post. Rules 1.7 and 1.9 need its caption. The popular clips check needs posts found by hashtag or brand. Zonal popularity needs a location. **For the hackathon, read public posts through Apify actors and cache every result.** Official OAuth is the only source of real audience location, so it stays post-hackathon.

## Scraping public posts (no OAuth)

| Option | What it gives P II | Price | Source |
| --- | --- | --- | --- |
| Apify TikTok Scraper (`clockworks/tiktok-scraper`) | Takes post URLs, hashtags, search terms or profiles. Returns `playCount`, `diggCount` (likes), `commentCount`, `shareCount`, `text` (caption), `hashtags`, `locationCreated`, `isAd`/`isSponsored`, `authorMeta.fans`. Covers 1.1, 1.7 caption, 1.9 and the popular clips check. | From **$1.70 per 1,000 results** (pay per event) | [Actor page](https://apify.com/clockworks/tiktok-scraper) |
| Apify Instagram Reel Scraper (`apify/instagram-reel-scraper`) | Reel views as `videoPlayCount`, `likesCount`, `commentsCount`, `caption`, `hashtags`, `locationName` when the reel is tagged. Confirm the views field on a live run. | Free plan $2.60, Starter $2.30 per 1,000 | [Actor page](https://apify.com/apify/instagram-reel-scraper) |
| Apify Instagram Scraper (`apify/instagram-scraper`) | Posts, profiles and hashtag search. A creator who hides likes returns `likesCount: -1`. | Free $2.70 → Business $1.50 per 1,000 | [Actor page](https://apify.com/apify/instagram-scraper) |
| Apify Instagram Hashtag Scraper | Recent posts per hashtag. The Free plan returns the first page only. There is no "top posts" option; Apify points to its search scraper for popular reels. | Free $2.60, Starter $2.30 per 1,000 | [Actor page](https://apify.com/apify/instagram-hashtag-scraper) |
| Apify platform | The Free plan includes **$5 of usage per month**, about 1,900–2,900 results. Starter is $19/month. | | [Apify pricing](https://apify.com/pricing) |
| ScrapeCreators | REST API, one credit per request. Lists TikTok profile-region and audience-demographics endpoints; whether those are measured or modelled is unverified. | 100 free credits; $47 for 25k | [ScrapeCreators](https://scrapecreators.com/) |
| EnsembleData | TikTok and Instagram REST API, 1–4 units per call. | 50 units/day trial; $100/month for 1,500 units/day | [Pricing](https://ensembledata.com/pricing) |

Apify publishes no latency figures. Expect a single-URL run to take tens of seconds including actor start-up (unmeasured). **Do not run a scraper live on stage**: cache the demo posts' results and fall back to them.

### Computing the engagement ratio

- TikTok: (`diggCount` + `commentCount`) / `playCount`.
- Instagram reel: (`likesCount` + `commentsCount`) / `videoPlayCount`. Treat `likesCount = -1` as "likes hidden" and decide whether the rule then uses comments only or is skipped.
- Views measured minutes after posting are close to zero. The payout rule needs a measurement delay (open decision in the requirements).

## Zonal popularity

- TikTok's `locationCreated` is the creator's region for a video, not where its audience is.
- Instagram's `locationName` exists only when a post has a location tag.
- Neither scraper returns audience location. Third-party "audience demographics" are often model estimates.
- **Demo:** use the creator's stated city and `locationCreated` as a proxy and label it as such. Real audience cities require the creator to connect Instagram (below).

## Official APIs (post-hackathon)

| API | Metrics | Audience location | Access |
| --- | --- | --- | --- |
| Instagram API with Instagram Login | Media insights: `views`, `reach`, `likes`, `comments`, `shares`, `saved`, `total_interactions` | `follower_demographics` by age, city, country and gender, for accounts with at least 100 followers | Professional accounts. `instagram_business_basic` + `instagram_business_manage_insights`. Advanced Access through App Review for accounts the app does not own. [Media insights](https://developers.facebook.com/docs/instagram-platform/reference/instagram-media/insights) · [User insights](https://developers.facebook.com/docs/instagram-platform/api-reference/instagram-user/insights) |
| TikTok Display API (Login Kit) | `view_count`, `like_count`, `comment_count`, `share_count`, `video_description`; follower counts via `user.info.stats` | None | Login Kit and product approval. [Video object](https://developers.tiktok.com/doc/tiktok-api-v2-video-object) · [Scopes](https://developers.tiktok.com/doc/tiktok-api-scopes) |
| TikTok Research API | Views, likes, comments, `region_code`, hashtags | Region only | Academic and non-profit researchers only, so it does not fit HYPEUP. [Research API](https://developers.tiktok.com/products/research-api/) |
| TikTok API for Business | Organic insights for an authorising Business or Creator account | Audience countries and genders (per third-party documentation; unverified on TikTok's page) | Business or Creator accounts. [Marketing API](https://ads.tiktok.com/help/article/marketing-api) |

This matches the P II sheet: Instagram OAuth first, with TikTok as the path forward.

## Terms and data protection

TikTok's and Meta's terms prohibit unauthorized automated collection. The Apify actors read logged-out public pages. Scraped creator data is still personal data under GDPR, so store only the fields a rule needs. This is not legal advice.

## Questions for the next investigator

- Does `apify/instagram-reel-scraper` return a non-zero `videoPlayCount` for the demo reels?
- How long does a single-URL TikTok run take end to end? Record five runs.
- Which hashtag search returns posts popular enough for the Pro check without a paid Apify plan?
