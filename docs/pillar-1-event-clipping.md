# Pillar I — AI Event Clipping (Lean Event Clip Studio)

> [2026-12-12 10:37] [@Cristian Andrei Pop] Aligned Pillar I requirements with `AGENTS.md`, `DECISIONS.md`, and `contracts/EventClip`.

HYPEUP turns uploaded `.mp4` event footage into up to **3 non-overlapping 7–15 second highlight clips** using FFmpeg and multimodal AI, aligned with the locked `EventClip` contract (`contracts/types.ts`, `contracts/schemas.py`).

See the [implementation research](pillar-1/implementation-research.md) and [Pillar I status tracker](pillar-1/STATUS.md) for options, costs and current work.

> [2026-12-12 11:08] [@Dorian-Dumitru Pop] The [Pillar 1 field guide](../pillar_1/README.md) includes a post-hackathon live pilot, a reproducible connection-reset rehearsal, concert and sponsor selection methods, and worked show budgets.

## Requirements

## Hackathon MVP Scope (12h–24h Sprint)

1. **Two selection modes:** Let the user pick **Find Event Highlights** or **Find Sponsor Appearances** for an uploaded `.mp4` recording.
2. **Up to 3 timestamped FFmpeg clips (7–15s):** Export up to 3 non-overlapping `.mp4` clips (`startSec`, `endSec`, `clipUrl`) via `services/ai-worker` (`POST /clips`), with optional opening text hook.
3. **Locked signals mapped to `EventClip.reasonTag`:**

   | `reasonTag` | Signal Definition |
   | --- | --- |
   | `CROWD_PEAK` | Rolling audio loudness/energy spikes (`ebur128`/`astats`) and scene activity verified by Gemini. |
   | `SPONSOR_VISIBLE` | Target brand/logo detection via Gemini multimodal vision using normalized `0..1000` `[ymin, xmin, ymax, xmax]` bounding boxes (shared with Pillar II). |
   | `CHORUS_DROP` | High-energy musical transitions or lyric/vocal peaks from audio energy + Deepgram Nova-3 word timestamps / Gemini audio-video check. |
   | `FIREWORKS` | Striking visual peaks detected via FFmpeg scene-change scoring (`scdet`) and verified by Gemini. |

4. **Deterministic stage-demo fallback:** `MOCK_AI=true` with local FFmpeg slicing must always produce valid `EventClip[]` responses offline so the live stage demo never depends on external APIs.

## Explicit Hackathon Guardrails (Out of MVP Scope)

Per `AGENTS.md` and `DECISIONS.md`, the following are **excluded** from the 24h hackathon build:
- **No interactive timeline editor** (no waveform/trimming UI or Peaks.js integration).
- **No live event ingest** (no RTMP/HLS/MediaMTX/Mux live streaming).
- **No multi-camera footage mixing** (single uploaded `.mp4` per job).
- **No custom YOLO training** (zero-shot/multimodal detection via Gemini).
- **Cut / Not planned — "Audio proximity":** Removed because physical distance cannot be reliably inferred from a single amplified concert audio mix.

## Post-Hackathon Roadmap

- Subject/logo-aware 9:16 crop reframing.
- Multi-segment footage mixing and editable timeline review.
- Live event ingest and low-latency clip suggestions.
- Quiet human-connection moments, artist speech sentiment, and image-quality filtering.
- Automated social publishing.
