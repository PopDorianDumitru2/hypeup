# Pillar I — Status

> [2026-12-12 10:37] [@Cristian Andrei Pop] Aligned Pillar I status with root `STATUS.md` and actual repository state.

See [Root Status](../../STATUS.md), [Requirements](../pillar-1-event-clipping.md), and [Implementation Research](implementation-research.md).

| Work | State | Notes / Next Action |
| --- | --- | --- |
| Requirements & scope | Aligned | Scoped to lean Event Clip Studio (`EventClip` contract, up to 3 FFmpeg clips, 4 `reasonTag`s); timeline editor, live ingest, and audio proximity cut from MVP. |
| Technical research & pricing | Verified | Web-verified Dec 2026 pricing and deprecations (`gemini-3.5-flash-lite`, Deepgram Nova-3); deprecated/unmaintained tools removed. |
| `services/ai-worker/` implementation | Not started | Only `services/ai-worker/README.md` exists in the repo. Scheduled for 12h–24h sprint after Pillar II 12h closed loop (`POST /audit`) is working. |

## Activity Log

- [2026-12-12 10:37] [@Cristian Andrei Pop] Audited Pillar I docs against `AGENTS.md`, `DECISIONS.md`, `contracts/`, and web sources; removed uncommitted prototype claims, deprecated Cloud Video Intelligence / MediaPipe AutoFlip, and out-of-scope timeline/live-ingest requirements.
- [2026-12-12 10:54] [@dorianpop1512@gmail.com] Paused by request after syncing the latest team scope and reviewing the original P1 sheet. The hackathon demo uses one uploaded recording, two selection modes and four allowed reason tags. The two margin signals were meme potential (research only) and audio proximity (cut from the MVP).
- [2026-12-12 10:54] [@dorianpop1512@gmail.com] Local prototype rehearsal: a generated 48-second MP4 yielded three non-overlapping 12-second clips starting at 18.5, 6 and 36 seconds in ranked order. One local run took 2.34 seconds from upload to results. Approving the first clip and adding an opening hook produced a playable 12-second edit. The shared AI worker still needs its own end-to-end rehearsal.
- [2026-12-12 10:54] [@dorianpop1512@gmail.com] Cached stage material: unzip the [synthetic rehearsal pack](stage-rehearsal.zip). Play highlight-1.mp4 for the highest-ranked result and opening-hook.mp4 for the edit. The optional sponsor-comparison.mp4 illustrates post-hackathon reframing. A centered crop lost the mark; the reference-guided crop retained a detected interval from 1.5 to 11.5 seconds.
- [2026-12-12 10:54] [@dorianpop1512@gmail.com] Resume point: test the supplied event recording with the supplied Coca-Cola artwork, verify sponsor timestamps on decoded frames, and run the shared worker's offline fallback through the demo UI. The hosted links were supplied for rehearsal. No Coca-Cola appearance or clip timestamp has been verified. [Event recording](https://www.youtube.com/watch?v=zWgsu04kUSg) · [Sponsor reference](https://www.yourcoca-cola.co.uk/images?url=https://static.thcdn.com/widgets/190-en/30/original-Thumbnail_Coca-Cola-082246_newheight-115730.png&format=webp&auto=avif&width=330&fit=cover&v=2)
