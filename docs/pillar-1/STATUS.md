# Pillar I status

Updated December 12, 2026. See the [event clipping requirements](../pillar-1-event-clipping.md) and [implementation options and costs](implementation-research.md).

| Work | State | Evidence or next action |
| --- | --- | --- |
| Requirements | Documented | Two selection modes, eight signals, editing and live support are in the requirements. |
| Local baseline | Smoke-tested | A synthetic 48-second MP4 had a louder tone at 20–30 s. The local worker ranked 19.5–31.5 s first. All three exports measured 12 s. Four focused tests passed for window selection and logo matching. |
| Implementation and cost research | First pass complete | The implementation note compares local, hybrid and managed paths, gives an itemized pilot budget and covers every P1 signal. |
| Concert signal research | Research complete | [Eight signals, provider costs and datasets](concert-signals.md). Next experiment: compare top-five editor acceptance and missed quiet moments on the same recordings. |
| Sponsor detection and editing research | Research complete | [Detection, portrait framing and editing](sponsor-and-editing.md). Next experiment: carry the detected logo corners into the crop and measure how often editors can read the mark after export. |
| Live and managed service research | Research complete | [Capture, clipping providers and live budget](live-and-providers.md). Next experiment: rehearse one feed, interrupt it and measure when an editor can play the first correct suggestion after reconnect. |
| Evaluation on concert footage | Next | Label interesting moments and sponsor appearances independently. Include quiet interactions, camera cuts, logos near frame edges and intervals with no sponsor. |
| Product decisions | Open | Define audio proximity, rules for mixing footage and the acceptable delay for live suggestions. |

The worker and tests above exist in the local HypeUp prototype. The shared repository currently contains documentation. Real-event accuracy and end-to-end live latency still need measurement.

## Activity log

- **2026-12-12** — Reviewed P1, inspected the local media worker, tested the baseline on generated media and checked provider documentation. Paid API spend for this research was $0.
- **2026-12-12** — Published the first implementation comparison and opened three parallel research tracks. Record each track’s evidence and next experiment in its own Markdown brief.
- **2026-12-12** — Completed the concert signal brief. Tested sponsor framing on an eight-second synthetic stage clip: the matcher found the edge logo from 1.125–7.000 s, and the centered portrait crop lost it completely.
- **2026-12-12** — Completed the sponsor/editing and live capture briefs. The live fixture recovered all 230 expected frames across two segment boundaries. Published provider prices and estimated costs are in the briefs. Real-event trials and paid-provider comparisons remain open.

## Next research update

Start with one authorized recording and its sponsor artwork. Save editor-marked highlight and sponsor intervals before running the baseline, then compare the baseline against paid video ranking on the same footage. Record the event ID, mode, accepted clips out of five, missed moments, measured cost and link to results here. Add a venue rehearsal entry once input and latency expectations are known.
