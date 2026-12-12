# [2026-12-12 11:08] [@Dorian-Dumitru Pop] Live rehearsal: what survived a connection reset

**Both exported clips decoded to the intended 190 source frames in order.** In a paced loopback test we interrupted the first encoder’s connection while it was transmitting, then connected a second encoder to the same listening port. The first clip survived the reset; the second was cut using the restarted source’s clock. The interrupted sender reported a broken pipe, as expected. No provider or paid model was involved.

## [2026-12-12 11:08] [@Dorian-Dumitru Pop] Reproduce

From the repository root on macOS or Linux, use Python 3.9+ and an FFmpeg build with libx264 and AAC (tested with **7.1**). The script uses loopback, SQLite and a temporary directory; it needs no footage, keys or service accounts. The quick run checks media correctness. The paced run takes roughly half a minute; the broken-pipe message from the first sender is intentional. The script returns success only if its checks pass.

```sh
python3 pillar_1/rehearse_live.py
python3 pillar_1/rehearse_live.py --realtime --drop
```

Use `--ffmpeg /path/to/ffmpeg` if the executable is outside PATH. Use `--realtime` without `--drop` for an uninterrupted comparison.

## [2026-12-12 11:08] [@Dorian-Dumitru Pop] What the fixture exercises

- Two 16-second H.264/AAC sources, 160×96 at 25 fps, have different pictures and tones. Each includes a binary source-frame number in the picture and two synchronized flash/beep markers. FFmpeg sends MPEG-TS over loopback TCP. A recorder writes four-second segments; the selector reads the completion list instead of guessing when a file can be opened.
- The **preselected** interval [3.20, 10.80) spans the 4- and 8-second boundaries. It tests extraction, not whether a detector can find a highlight. For each connection, the decoded pictures from the first three joined segments were compared by hash to all 300 corresponding source pictures. The final MP4 is lossy, so instead of comparing pixel hashes we decode its frame numbers and check **every ID from 80 through 269**, its presentation time, and the flash/beep alignment on a common output clock.
- The receiver forces a TCP reset approximately 14 seconds after the first packet. A second sender with timestamps starting again from zero connects to the same listener after a pause. The harness explicitly gives it a new recording interval. Segment IDs 0, 1 and 2 can repeat safely in the second interval. Replayed notices in the same interval insert no new rows after the SQLite journal is reopened. A request spanning the two intervals is refused.
- Four seconds is a fixture parameter. The example in the [venue runbook](live.md) uses six. Selecting pieces by integer division is valid only for this fixed-rate fixture with aligned keyframes; a deployed recorder must index actual source timestamps and observed segment boundaries.

## [2026-12-12 11:08] [@Dorian-Dumitru Pop] Observations on one machine

One paced fault-injection run on macOS arm64, FFmpeg 7.1. Times start at the receiver’s first packet **for each connection**, not the camera action or encoder startup. These are two observations, not a latency percentile.

| Measurement | First connection | Restarted connection |
| --- | ---: | ---: |
| First received packet → all three requested segments observed closed | 13.825 s | 15.438 s |
| Observed closure → local MP4 finalized, before verification | 0.036 s | 0.298 s |
| MP4 finalized while sender process was still running | Yes | No |
| Source pictures matching after segmentation | 300/300 | 300/300 |
| Output frame IDs recovered, in order | 190/190 | 190/190 |
| Flashes, in output seconds | 1.40 and 5.40 | 1.40 and 5.40 |
| Audio marker minus video marker, measured in 10 ms audio windows | +20 ms, +20 ms | +20 ms, +20 ms |
| Duplicate notices ignored after reopening the journal | 3/3 | 3/3 |

The reset happened at **14.012 s**; the first encoder exited with a write error. Both files were usable afterward. The second file finalized after its sender exited, despite a sub-second render. That is a reason to measure capture/segment closure and player readiness independently of render speed. These times do not include model selection, network delivery to an editor or browser decoding.

## [2026-12-12 11:08] [@Dorian-Dumitru Pop] The missing frame and what remains untested

The initial export reported 7.60 s but decoded to **189** video frames. In an isolated comparison the joined source decoded to 300 frames; trimming alone emitted 190. After MP4 encoding without an explicit output rate, decoding still produced 189 even with frame-rate passthrough on the decoder. Declaring the known 25 fps output rate restored all 190 in this constant-rate fixture. The test now also decodes the frame-number strip so a duplicated picture cannot hide an omitted one. Do not impose 25 fps on arbitrary venue or phone footage; preserve the intended presentation timestamps and verify the export.

The rehearsal does not detect an unannounced clock reset, measure uplink recovery, implement HLS or SRT, recover partially written segments, or guarantee that jobs interrupted after journaling will finish. The journal exercise checks duplicate keys, not crash recovery. The next venue run should verify camera-to-device playback, behavior through an uplink-only outage, and audio sync on the actual encoder and player. Use the [failure drills and release criteria](live.md) before committing to a turnaround time.
