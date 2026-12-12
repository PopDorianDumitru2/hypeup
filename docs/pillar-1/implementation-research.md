# Implementing Pillar I — Lean Event Clip Studio

> [2026-12-12 10:37] [@Cristian Andrei Pop] Audited and replaced unverified/deprecated claims with web-verified Dec 2026 specs aligned to `services/ai-worker/`.

December 12, 2026 · [Requirements](../pillar-1-event-clipping.md) · [Status](STATUS.md)

| Follow-up brief | Decision it supports |
| --- | --- |
| [Concert signals](concert-signals.md) | Which cues recover moments an editor would post, and when is song recognition worth its cost? |
| [Sponsor detection and editing](sponsor-and-editing.md) | How can a sponsor stay readable through a portrait crop, hook or camera switch? |
| [Live capture and providers](live-and-providers.md) | Which ingest option meets the venue's requirements, and how much delay and spend does it add? |

## Current Repository Reality

`services/ai-worker/` currently contains only `README.md` — no worker code, logo matcher, or tests are committed yet. Uncommitted local prototype references (`worker/studio.py`, `worker/analyze.py`, `worker/logo.py`, and synthetic test counts) have been removed until implemented and verified in this repository.

## Recommended Hackathon Architecture (`services/ai-worker`, Port `8001`)

Start from an uploaded `.mp4` and two modes (**Find Event Highlights** or **Find Sponsor Appearances**), reusing the same pipeline primitives as Pillar II:

## Three implementation paths

1. **Local FFmpeg Pre-Filter & Slicer (Zero API Cost):**
   - Measure audio loudness/energy spikes (`ebur128` / `astats`) and scene cuts (`scdet`) to shortlist candidate 15–20s windows.
   - Slice and export up to 3 non-overlapping 7–15s `.mp4` clips matching `EventClip` (`contracts/schemas.py`).
   - Powers the deterministic `MOCK_AI=true` fallback for live stage demos.

2. **Speech-to-Text (Primary — Deepgram Nova-3, Aligned with `.env.example`):**
   - Native Romanian (`ro`) and automatic language detection (`detect_language=true`) with word-level timestamps and per-second billing (no minimum duration).
   - Verified pre-recorded pricing: **`$0.0043–$0.0048/min`** monolingual (`~$0.26–$0.29/hr`) and **`$0.0052–$0.0058/min`** multilingual (`~$0.31–$0.35/hr`).
   - *Post-hackathon batch alternative:* **Groq Whisper Large v3 Turbo** (`$0.04/hr`, 10s minimum billed duration, 25 MB free / 100 MB paid upload limit) if optimizing pure batch cost at scale.

3. **Selective Multimodal Ranking & Logo Detection (`gemini-3.5-flash-lite`):**
   - **Model ID:** Default to `gemini-3.5-flash-lite` (GA since July 21, 2026; no shutdown date announced; configurable via `GEMINI_MODEL`). **Do not** default to `gemini-3.1-flash-lite` (scheduled shutdown May 7, 2027).
   - **Verified Standard Pricing (`ai.google.dev`):** **`$0.30 / 1M`** input tokens (text, image, video, audio) and **`$2.50 / 1M`** output tokens (including thinking tokens).
   - **Verified Token Accounting:** **70 video tokens/frame** at `MEDIA_RESOLUTION_LOW` / `MEDIA_RESOLUTION_MEDIUM` / default (`280` at `MEDIA_RESOLUTION_HIGH`), ~5 text tokens per `MM:SS` timestamp, and ~25–32 audio tokens/s (budgeted conservatively at 32/s).
   - **Illustrative 1-Hour Source Budget (Selective Windows):** Twelve 20s candidate windows (`240s` at 1 FPS low/medium resolution) + `3,600` prompt tokens + `2,400` output tokens:
     - Video + timestamps: `240 × (70 + 5) = 18,000` input tokens
     - Audio: `240 × 32 = 7,680` input tokens
     - Prompt text: `3,600` input tokens → **`29,280` total input tokens (`$0.0088`)** + **`2,400` output tokens (`$0.0060`)** ≈ **`$0.015`** in Gemini model fees per source hour.
     - *Sensitivity check:* Scanning all 60 minutes continuously at 1 FPS low/medium res consumes `3,600 × (70 + 5 + 32) = 385,200` media input tokens (`~$0.116` input alone).
   - **Shared Sponsor Logic:** Outputs `0..1000` `[ymin, xmin, ymax, xmax]` logo boxes and `reasonTag` (`CROWD_PEAK`, `SPONSOR_VISIBLE`, `CHORUS_DROP`, `FIREWORKS`).

## Verified Build-vs-Buy Comparison

| Path | Verified Pricing / Terms (Dec 2026) | Fit for HYPEUP |
| --- | --- | --- |
| **Custom FFmpeg + Deepgram Nova-3 + Gemini 3.5 Flash-Lite (Chosen)** | `~$0.28–$0.37/hr` (Deepgram Nova-3 + Gemini selective windows; `~$0.055/hr` if swapped to Groq Whisper batch) + worker compute | Full control over `EventClip` contract, sponsor rules, Romanian speech, and `MOCK_AI=true` demo fallback. |
| **OpusClip (Benchmark only)** | Pro `$29/mo` (`300` credits/mo, 1 credit = 1 min); API in beta on Pro/Max/Business with **10-credit minimum per API project** | Too rigid and costly per short API job; cannot enforce custom sponsor-verification contracts. |
| **TwelveLabs (Post-hackathon archive search)** | Free `3 GB` storage; Plus `$29/mo` (`50 GB` Managed Intelligence storage + workload allowance) | Only worthwhile post-hackathon if organizers repeatedly search large multi-event video archives. |

## Explicitly Rejected / Deprecated Technologies (Do Not Use)

- **Google Cloud Video Intelligence API (Logo Recognition):** Deprecated September 14, 2026; permanent shutdown **September 14, 2027**. Google directs new video workloads to Gemini.
- **MediaPipe AutoFlip:** Unmaintained legacy C++ pipeline in `google-ai-edge/mediapipe`. Out of MVP scope; use simple FFmpeg crop/scale if reframing is added later.
- **AudD for Chorus Boundaries:** Enterprise endpoint (`enterprise.audd.io`, billed at 1 request per 12s scanned) returns track metadata and `start_offset`/`end_offset`, not chorus vs. verse structure (which requires separate APIs like Audjust/Audial and breaks on live covers).
- **TensorFlow Hub (`tfhub.dev`) YAMNet:** Standalone `tfhub.dev` UI was sunset and migrated to Kaggle Models (`google/yamnet`). Unnecessary TensorFlow dependency when FFmpeg loudness spikes + Gemini cover MVP needs.
- **Peaks.js / MediaMTX / Mux / `mir-aidj/all-in-one`:** Excluded from 24h hackathon scope (no editable timeline or live RTMP/HLS ingest). Note: `mir-aidj/all-in-one` is MIT-licensed code, but carries heavy PyTorch/Demucs/NATTEN dependencies and separate checkpoint license checks.
