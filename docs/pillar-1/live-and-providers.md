# Live event capture and clipping providers

Research checked December 12, 2026. [Pillar I requirements](../pillar-1-event-clipping.md) · [Implementation research](implementation-research.md) · [Status](STATUS.md)

For a first venue trial, feed one camera into a recorder and run HypeUp’s selector on short, completed recording segments. Choose MediaMTX if the operator can record on site. Choose Cloudflare Stream if the venue can send a feed but the team wants hosted playback and recording. In both cases, keep the source recording and the editor’s in/out points. This lets HypeUp deliver an exact 7–15 second export after an editor adjusts a suggestion.

## Options worth testing

| Option | Role in P1 | Evidence and tradeoff |
| --- | --- | --- |
| MediaMTX + FFmpeg | Accept the venue feed, record fragmented MP4, and enqueue each completed segment for local analysis. | MediaMTX supports SRT and RTMP. Its example uses one-second recording parts and one-hour segments. For a live pilot, try six-second segments and measure the actual closure times with the venue encoder. The completion hook fires on a whole segment. Local costs include the host, disk, network and operator. [Supported protocols](https://github.com/bluenviron/mediamtx) · [Recording configuration and hooks](https://mediamtx.org/docs/features/record) |
| Cloudflare Stream | Receive RTMPS or SRT, record, and show recent footage to the editor over HLS. | The preview manifest covers up to five minutes. Read the recording ID and preview offset from its response headers. A clip request uses recording-relative time and accepts up to 60 seconds. Instant clips depend on the recording remaining available. Export an accepted clip before deleting its source. [Live inputs](https://developers.cloudflare.com/stream/stream-live/) · [Live clipping API](https://developers.cloudflare.com/stream/stream-live/live-instant-clipping/) |
| Mux Video + Robots | Managed live DVR and clip previews, with a second managed option for ranking a recorded asset. | Mux prices 720p Plus input from $0.025/minute. Instant HLS clipping uses segment boundaries and can overshoot the requested interval by seconds. For a recorded comparison, Robots can return candidate times using transcripts or visual shots. The published key-moment rate is $0.004/input minute plus $0.02/job, with potential shots charges. Verify eligibility and completion times on an active recording before relying on Robots during a show. [Pricing](https://www.mux.com/pricing) · [Instant clip precision](https://www.mux.com/docs/guides/create-instant-clips) · [Find Key Moments](https://www.mux.com/docs/api-reference/robots/find-key-moments) |
| OpusClip | Benchmark a managed editor on the same recorded concert and compare its finished clips with HypeUp’s. | Pro lists $29/month. API projects consume workspace credits at one per source minute with a ten-credit minimum. The Pro Beta and Max API cap is 900 credits per workspace per calendar month and requires sufficient account credits. Check both the workspace balance and API access. One 90-minute project consumes 90 credits. Ninety one-minute projects would consume 900 under the minimum. [Plan pricing](https://www.opus.pro/pricing) · [API limits](https://help.opus.pro/api-reference/limitation) · [Per-project metering](https://www.opus.pro/tools/ffmpeg-alternative) |

## Worked pilot budget

Assume one 90-minute RTMPS input, one month of retention, and a new Cloudflare Stream account. The analysis worker reads 90 billed minutes once and two editors each watch 90 billed minutes. The team keeps HypeUp’s rendered exports locally. The assumptions yield 90 stored minutes and 270 delivered minutes.

| Item | Calculation | USD |
| --- | --- | ---: |
| Ingest and provider encoding | Included | $0.00 |
| Recording capacity | One prepaid block of 1,000 minutes for the month | $5.00 |
| Playback and worker reads | 270 delivered minutes × $1 / 1,000 | $0.27 |
| **Stream subtotal** | **First month for this pilot** | **$5.27** |

With sufficient storage capacity already purchased, this example adds $0.27 in delivery. Each extra complete feed read adds about $0.09. Buffering, replays and downloads affect the actual meter. Add analysis, final encoding, export storage, connectivity and tax when comparing total spend. At 6 Mbit/s, a 90-minute source copy occupies about 4.05 GB before container overhead. This budget is a calculation from list prices. Research used $0 of paid services. [Cloudflare Stream billing](https://developers.cloudflare.com/stream/pricing/)

## Timekeeping, reconnects and exports

1. Keep each camera’s source identifier, recording identifier, presentation timestamps and time base. Store the observed mapping to UTC separately. On a timestamp reset, codec change or new provider recording, start a new interval and keep the gap on the timeline. Use a shared flash or slate to estimate cross-camera offset and drift before mixing angles.
2. Keep at least the previous 15 seconds of media when a segment closes. Analyze boundary-spanning moments using the preceding and current segments. Deduplicate suggestions with overlapping source intervals. A stable job key consisting of recording, continuity interval, segment sequence and detector version makes retries safe after a worker restart.
3. For Cloudflare previews, add the preview start offset to the player's selection time. For Mux, program date/time approximates encoder contribution arrival at the provider. Store which clock each timestamp came from. A disconnect can preserve the Mux asset within its configured reconnect window or result in a new asset afterward. Mark gaps and reconnect slates so the selector can skip them. [Cloudflare preview headers](https://developers.cloudflare.com/stream/stream-live/live-instant-clipping/) · [Mux recording lifecycle](https://www.mux.com/docs/guides/stream-recordings-of-live-streams) · [Mux reconnect settings](https://www.mux.com/docs/guides/handle-live-stream-disconnects)
4. Let the editor preview early. Use decoded frames from the recorded source to make the final cut, apply the chosen crop and hook, and verify duration and audio sync with ffprobe. A highlight spanning missing media should expose the gap for trimming.

**Local evidence.** An FFmpeg fixture used an 18-second 25 fps synthetic H.264 recording, two-second keyframes and three six-second MP4 segments with timestamps reset. After concatenation, trimming the 4.20–13.40 second interval and encoding losslessly produced 230 frames. Every decoded frame hash matched the corresponding source frame (indices 105 through 334). This validates extraction across two segment boundaries on continuous video. Audio sync, network capture, encoder restarts and venue latency remain to be tested.

## Field trial and handoff

- **Agree on the target.** Ask the venue for encoder/protocol, resolution, keyframe interval, uplink, number of camera feeds and access to a backup recording. Ask the editor how soon a suggestion must appear and whether a rough preview is sufficient at that deadline.
- **Measure from the action.** Use a synchronized visible clock or timed flash and beep in a rehearsal. Log when the action ends, the last necessary frame arrives, the segment closes, the detector returns, the suggestion is playable in the editor and final export finishes. Report median and 95th-percentile delay for suggestions and exports separately, with the number of observations. Track missed events, duplicate suggestions and drift from the source.
- **Exercise failure cases.** Place a marked event across a segment boundary. Disconnect the encoder for shorter and longer than the provider reconnect window, restart the worker with work queued, and replay a completion notification. Inspect gap handling, duplicate clips, timestamp continuity, source freshness and post-reconnect A/V sync.
- **Make the buying decision on the same footage.** Compare HypeUp, Robots and OpusClip on editor-accepted clips, sponsor visibility after cropping, time spent fixing each clip and total cost per accepted clip. Keep separate figures for footage capture and semantic selection. The outstanding field evidence is real-event acceptance, end-to-end delay, and how the venue behaves during an uplink dropout.
