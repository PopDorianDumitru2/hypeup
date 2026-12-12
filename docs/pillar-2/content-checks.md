# Checking what the clip says and shows

> [2026-12-12 11:20] [@david] Research snapshot. Prices checked December 12, 2026. No model is locked: providers are configuration. [P2 requirements](../pillar-2-verification-escrow.md) · [Implementation research](implementation-research.md) · [Status](STATUS.md)

Rules 1.2–1.7 depend on what is said, shown and written in a short influencer clip (7–60 s, Romanian or English, often over music). Rule 1.8 is a file property. **Start with one transcript with word timestamps and one multimodal call that returns structured JSON for logos, sentiment, disclosure and safety. Check duration and hashtags in code.** Add a dedicated visual safety classifier when evidence must be auditable.

## Transcript with word timestamps (rules 1.2, 1.4, 1.6)

| Option | What it gives | Price | Caveat |
| --- | --- | --- | --- |
| Deepgram Nova-3, pre-recorded | Word timestamps. Romanian supported, monolingual and multilingual. | $0.0043/min monolingual, $0.0052/min multilingual | No published behaviour on music. [Pricing](https://deepgram.com/pricing) · [Languages](https://developers.deepgram.com/docs/models-languages-overview) |
| Groq Whisper Large v3 / v3 Turbo | Word timestamps with `verbose_json` | $0.111/h or $0.04/h; 10 s minimum per request | Romanian is in Whisper's language set but not named on Groq's page. [Speech-to-text](https://console.groq.com/docs/speech-to-text) |
| OpenAI transcribe models | Text, language detection, prompting for brand names | $0.003–0.006/min | **No word timestamps** except deprecated `whisper-1`. [Speech-to-text guide](https://developers.openai.com/api/docs/guides/speech-to-text) |
| Local faster-whisper | Word timestamps, offline | Compute only | Whisper can invent text over silence and music. Enable `vad_filter`. [faster-whisper](https://github.com/SYSTRAN/faster-whisper) |

No vendor documents accuracy on music-heavy clips. Match phrases and brand names fuzzily (diacritics, "Red Bull" vs "redbull") and keep the matched words and timestamps as evidence.

## Logo and product placement (rule 1.3)

| Option | What it gives | Price | Caveat |
| --- | --- | --- | --- |
| Multimodal model on sampled frames (for example Gemini) | Open-vocabulary detection from a prompt. Gemini returns `box_2d` as `[ymin, xmin, ymax, xmax]` in 0–1000, matching our `LogoDetection.box2d`. | Flash-Lite tiers list $0.10–0.30 per 1M input tokens. An image is 258 tokens per 768×768 tile; video is about 100 tokens/s plus 32 audio tokens/s at default settings. | Boxes from individual frames are more reliable than from a video prompt. [Pricing](https://aistudio.google.com/docs/pricing) · [Video](https://aistudio.google.com/docs/video-understanding) · [Images](https://aistudio.google.com/docs/image-understanding) |
| Google Cloud Vision logo detection | Known-logo database with boxes per image | 1,000 free units/month, then $1.50 per 1,000 | Only logos Google already knows. [Pricing](https://cloud.google.com/vision/pricing) |
| Google Video Intelligence logo recognition | Logo tracks with timestamps | 1,000 free min/month, then $0.15/min | [Pricing](https://cloud.google.com/video-intelligence/pricing) |
| OWLv2 or Grounding DINO, local | Open-vocabulary boxes; OWLv2 can match an example image | Compute only | Weak on small or stylised marks. A reference image helps product matching. |

Pillar I's sponsor detector produces the same box format. Share the detector, not two implementations.

## Sentiment (rule 1.5)

Add a sentiment label and a one-line justification to the multimodal call already being made. That adds a few hundred output tokens, well under $0.001. A text-only classifier on the transcript is equally cheap but misses tone and sarcasm. Decide on quality, not cost.

## Brand safety (rule 1.7)

| Option | Coverage | Price | Caveat |
| --- | --- | --- | --- |
| OpenAI `omni-moderation-latest` | Text and images | Free | Hate categories score **text only**, so it will not catch symbols in frames. Use it for transcript and caption. [Moderation](https://developers.openai.com/api/docs/guides/moderation) |
| AWS Rekognition content moderation | Visual "Hate Symbols" category with Nazi Party, White Supremacy and Extremist labels | $0.001/image; $0.10/min stored video | Visual only. [Categories](https://docs.aws.amazon.com/rekognition/latest/dg/moderation-api.html) · [Pricing](https://aws.amazon.com/rekognition/pricing/) |
| Hive visual moderation | Nazi, KKK and extremist classes | $3 per 1,000 requests | Unverified whether hate classes are included at that rate. [Pricing](https://thehive.ai/pricing) · [Classes](https://docs.thehive.ai/docs/class-descriptions-hate-bullying) |
| Google Video Intelligence explicit content | Adult content only | $0.10/min after free tier | **Does not cover hate symbols.** [Docs](https://docs.cloud.google.com/video-intelligence/docs/analyze-safesearch) |
| Prompted multimodal check | Transcript, audio, frames and caption together, with context | Inside the existing call | Not a calibrated classifier. Pair with a dedicated one for evidence. |

Competitor logos (`bannedCompetitors`) come from the logo detector, not the safety check.

## Duration (rule 1.8)

`ffprobe -v error -show_entries format=duration -of csv=p=0 clip.mp4`. Free, deterministic, no model.

## Cost per 30-second audit

Paid-tier list prices, free tiers ignored. Actual tokens depend on resolution, prompt and retries.

| Combination | Arithmetic | Total |
| --- | --- | ---: |
| Budget: Groq Turbo + Flash-Lite-class model + free text moderation | Transcript 30 s × $0.04/h = $0.0003. Model input 4,000 tokens × $0.25/M = $0.0010, audio 960 × $0.50/M = $0.0005. Output 1,000 × $1.50/M = $0.0015. | **≈ $0.003** |
| Balanced: Deepgram multilingual + Flash-class model + Rekognition on 30 frames | $0.0026 + about $0.009 model + 30 × $0.001 | **≈ $0.04** |
| Specialist APIs: Video Intelligence logo + explicit, Hive on 30 frames, transcription | $0.0015 + $0.075 + $0.05 + $0.09 | **≈ $0.22** |

The current mock scorecard reports `auditCostUsd: 0.011`, within this range.

## Questions for the next investigator

- On five real Romanian influencer clips over music, which transcript finds the brand name and the disclosure phrase?
- Does frame-level detection find the brand on cans, shirts and LED screens at 2% screen area?
- Does a prompted safety check flag a Nazi symbol in a frame that the text moderation misses? Test with a public-domain historical image, not generated hate content.
