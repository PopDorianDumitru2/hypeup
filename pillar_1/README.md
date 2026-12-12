# [2026-12-12 11:07] [@Dorian-Dumitru Pop] Pillar 1: from a concert moment to a publishable clip

**Start the live pilot with one venue feed, a recorder on site and an editor on the same network.** If the uplink drops just as the crowd sings the chorus back, the venue still has the footage. Show the editor a short preview as soon as the recording contains the response. Once they approve the cut, render the exact MP4 and verify what survived the edit.

The [hackathon build](../docs/pillar-1-event-clipping.md) stays smaller: one uploaded MP4, a choice between highlights and sponsor appearances, and up to three non-overlapping 7–15 second clips. The live pipeline is a **post-hackathon proposal**. The team’s [cached upload demo](../docs/pillar-1/STATUS.md) and our [live loopback rehearsal](live-rehearsal.md) test different parts of that path.

| Read | What you can decide |
| --- | --- |
| [Live pipeline, prices and venue runbook](live.md) | Local recorder vs Cloudflare vs Mux; where previews come from; how to budget for latency; what to do when the encoder, uplink or worker fails. |
| [Live rehearsal and results](live-rehearsal.md) · [Runnable fixture](rehearse_live.py) | What happened to actual audio and video when a sender was interrupted, a second encoder connected, and the same segment notification was replayed. |
| [Finding concert moments](concert-signals.md) | How to shortlist and rank all eight original ideas, when to abstain, where quiet moments disappear, and whether music identification or multilingual transcription pays for itself. |
| [Finding sponsors and making the edit](sponsor-editing.md) | Which sponsor appearances sampling will miss; how to measure false matches; how to retain a readable mark through a portrait crop, hook or angle change. |

## [2026-12-12 11:07] [@Dorian-Dumitru Pop] What one 90-minute show could cost

USD planning example for **one camera and one audio mix**, using the published rates linked below. These are modelled charges, not invoices or measured processing times. Choose the passes the editor needs.

| Work for this show | Assumptions | Estimated charge |
| --- | --- | ---: |
| Find highlights on an uploaded recording | [Deepgram Nova-3 prerecorded](https://deepgram.com/pricing): 90 min × $0.0043 monolingual or $0.0052 multilingual; add about $0.021 for the selective video review below. | **$0.41 / $0.49** |
| Find a sponsor across the recording | [Reference plus sampled event frames](sponsor-editing.md); one high-detail frame every 12 s or every 2 s, ten per call. Before dense verification of candidate appearances. No transcription assumed. | **$0.18 / $1.11** |
| Review remotely during a show, then analyze the recording | [Cloudflare scenario](live.md): 90 stored minutes for a month, 270 delivered minutes including worker and two editor reads. $5.27 first storage block and delivery **combined**, plus the $0.49 multilingual recorded analysis. | **$5.76**, or **$0.76** with enough prepaid storage |
| Compare hosted capture on the same workload | [Mux 720p Plus scenario](live.md): $2.25 input + $0.216 storage + $0.216 delivery before allowances. This row is capture and playback only. | **$2.68 gross**; potentially $0 incremental with unused account allowances |

The highlight estimate sends eighteen 20-second windows for video review, just **6.7% of the show** if none overlap. At 1 fps assume 70 video tokens, five timestamp tokens and 25 audio tokens per second; allow 300 prompt and 200 output tokens per window. That gives 41,400 input tokens × $0.30/M + 3,600 output tokens × $2.50/M = **$0.02142** with [Gemini 3.5 Flash-Lite standard pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite) and [media token accounting](https://ai.google.dev/gemini-api/docs/media-resolution). Include output thinking tokens, retries and verification when replacing estimates with billing data. A live transcription pass uses its own streaming rate; do not also bill a prerecorded pass unless both actually run.

Compute, on-site equipment and staff, extra storage/egress, media rights, tax and editor review are outside these subtotals. For a worker example, [AWS Fargate in US East, Linux/x86](https://aws.amazon.com/fargate/pricing/) at $0.04048/vCPU-hour + $0.004445/GB-hour gives about **$0.0494 per running hour** for 1 vCPU and 2 GB. Multiply by measured worker hours, not the length of the recording. An existing venue laptop has no cloud compute charge but still needs operating time and disk space.

Editor time can outweigh the API bill. At an **assumed** $30/hour, ten minutes reviewing two accepted multilingual highlights makes the above $0.49 model bill about **$2.75 per accepted clip** including review, before infrastructure. For sponsor search, the denser scan adds about $0.92 per show: saving just under two editor minutes would cover it. Measure whether the additional appearances are actually usable. If none are accepted, report the spend and zero acceptances instead of dividing by zero.

## [2026-12-12 11:07] [@Dorian-Dumitru Pop] What to prove before promising live clips

1. **Can we deliver the moment on time?** Let two editors mark a held-out set before seeing suggestions. Replay the feed in time order. Start the latency clock when the action ends and stop it when a device at the venue can actually play the suggestion. Count marked moments that never arrive. The proposed 30-second target in the [runbook](live.md) is for discussion with the editor.
2. **Would the editor use the result?** Compare the local shortlist, shortlist plus video review, and a pass that can see the quieter footage. Record whether the event was missed, poorly ranked, or spoiled by the cut. Review the final sponsor MP4 at phone size. Readable seconds and minutes spent fixing each clip matter more than raw detections.
3. **Can the operator recover?** Disconnect the uplink independently of the camera, then restart the encoder. Keep locally recorded footage and approved cuts, flag missing intervals, and verify the first correct suggestion after reconnect. Only the narrow mechanics described in the [rehearsal](live-rehearsal.md) have been tested here; the field trial still needs a real feed, an editor device and a venue-length recording.
