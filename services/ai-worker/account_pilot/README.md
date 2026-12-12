# [2026-12-12 11:17] [@Dorian-Dumitru Pop] A spoken CTA from a phone LIVE, in HypeUp before the show ends

Go LIVE in the **normal TikTok app on your phone**. On a Mac beside it, use a camera and microphone you control to capture the same performance, or a creator-controlled mirror that provides both picture and sound. Say **“Intră pe linkul din bio pentru hackathonul Hackstage!”** The HypeUp pilot watches that second input. Its local review page shows only qualifying clips; it has no player or route for the input stream.

This is an opt-in experiment in the worker lane, separate from the shared upload demo and its four `EventClip` reason tags. The quote is a review candidate, not a new public contract, verified speaker identity, endorsement, or payout decision.

## [2026-12-12 11:17] [@Dorian-Dumitru Pop] Where the data comes from

| Mode | Video and audio | How HypeUp gets the words |
| --- | --- | --- |
| Live pilot | A creator-controlled MPEG-TS pipe to this machine. A second camera is a different angle of the same performance; a mirror must actually supply intelligible audio. | Explicitly enable Deepgram Nova-3 and select Romanian. Only the audio windows go to the provider. Never uses replay labels. |
| Recording replay | A local recording supplied by the operator. | Explicitly choose transcription, or supply a clearly labeled JSON rehearsal transcript. |
| Offline CTA demo | A locally generated test pattern and Romanian synthesized speech. No TikTok data. | The sentence and approximate word times are supplied as scripted labels. This checks selection, rendering and delivery, not recognition accuracy. |

[TikTok Login Kit](https://developers.tiktok.com/doc/login-kit-overview/) can let an influencer connect an account. [Display API](https://developers.tiktok.com/doc/display-api-overview/) covers profile and posted video data. Neither documents a general permission for HypeUp to receive the ongoing audio/video of an ordinary phone LIVE. In this pilot the account label is entered by the operator; no login, handle polling, or media retrieval from TikTok is implemented. A creator replay available after a broadcast cannot meet a before-end deadline.

For influencer onboarding, separate **Connect TikTok** (identity) from **Enable clipping for this session** (media source, audio transcription, who can see the resulting clips, and when they are deleted). Let the creator stop capture and revoke the connection independently. A phone-only, login-only rollout needs an approved real-time media provider or platform integration; the second-camera pilot does not establish that capability.

## [2026-12-12 11:17] [@Dorian-Dumitru Pop] Rehearse without keys

From the repository root, use a recent Python 3 and FFmpeg with libx264 and AAC. The synthetic voice uses macOS `say` (Romanian voice Ioana) or Linux `espeak-ng`. If your FFmpeg is not on PATH, pass `--ffmpeg /absolute/path/to/ffmpeg` to the worker.

1. In one terminal start the review screen. The output directory may not exist yet:

   ```sh
   cd services/ai-worker
   python3 -m account_pilot.review --output ../../tmp/cta-rehearsal --port 8765
   ```

2. Open <http://127.0.0.1:8765/>. From another terminal at the repo root:

   ```sh
   cd services/ai-worker
   python3 -m account_pilot demo --pace --output ../../tmp/cta-rehearsal
   ```

The screen should initially be empty. It polls for **finished** MP4s and preserves current playback as more clips arrive. The packaged acoustic fixture is also available as `demo --detect peak`; it tests loudness, not speech. Choose a **new output directory** per session so a stale clip cannot be mistaken for a fresh result.

## [2026-12-12 11:17] [@Dorian-Dumitru Pop] Run the live pilot on a Mac

First, get the creator's permission for the second capture and sending its audio to Deepgram. Make `DEEPGRAM_API_KEY` available to the worker in your **local shell**; keep it out of source control, the browser and the account label. Verify the devices with a dry run before opening TikTok. In particular, a mirrored screen without its audio cannot detect a spoken CTA.

Start the review server as above with a fresh directory such as `../../tmp/hackstage-live-01`. From the same working directory in a second terminal, list and select the AVFoundation video and audio indices:

```sh
ffmpeg -hide_banner -f avfoundation -list_devices true -i ""
```

For example, if **0** is the intended camera and **0** the intended microphone, go live on the phone and run the following on the Mac. Replace the indices and public label as appropriate. The pipe is local; this command does not send video to TikTok or start the phone broadcast.

```sh
ffmpeg -hide_banner -loglevel error -f avfoundation -framerate 30 -i "0:0" \
  -c:v libx264 -preset ultrafast -tune zerolatency -pix_fmt yuv420p -g 30 \
  -c:a aac -ar 48000 -f mpegts pipe:1 | \
  python3 -m account_pilot live --media-stdin --account @your-handle \
    --language ro --deepgram --seconds 120 --output ../../tmp/hackstage-live-01
```

The detector accepts explicit Romanian calls to action (including common spellings of the name); the card quotes only words it actually matched. For a campaign that requires the **full** line, add `--phrase 'Intră pe linkul din bio pentru hackathonul Hackstage'`. A generic CTA can otherwise qualify even if the brand was not recognized. No match means zero clips; failure is displayed separately. An operator can stop capture with Ctrl-C. Keep the review server running to play already completed clips.

## [2026-12-12 11:17] [@Dorian-Dumitru Pop] What to expect

The recorder normalizes the second feed to its own session clock, closes short local segments, and sends timestamped PCM windows for recognition. The detector waits for enough recorded context, then renders a non-overlapping 7–15 s candidate. The page receives the MP4 only after it is finalized. No input stream, full recording, key or transcript service is exposed to the review page. Temporary source segments are removed on normal exit; saved clips and their quoted evidence remain on the operator's disk until removed. Review is local-only; there is no multi-user login or hosted clip distribution in this pilot.

Nova-3 receives six seconds of audio every three seconds, so sustained use approaches two billed audio minutes per source minute. At [Deepgram’s published prerecorded monolingual rate](https://deepgram.com/pricing) of $0.0043/min, two minutes of source audio cost about **$0.017** before credits or tax, excluding compute. An unavailable provider or input stops the session; it never substitutes a synthetic clip. Stream disconnects start a new session, rather than joining footage across a gap. Output is limited to three clips per run and ten minutes of source material.

**Evidence so far:** in a paced 30-second synthetic Romanian replay, the browser showed one 5–14 s clip and its scripted quote while the session was still receiving footage. This was not a TikTok broadcast or a live transcription test. The next acceptance test is one actual phone LIVE: say the CTA once, then a near miss (“Nu intra pe linkul din bio”), and remain live for at least 30 seconds afterward. Record when the speaker finishes and when the editor can first play the correct clip. Confirm the near miss produces no second clip, with a long enough gap to avoid suppression by the preceding cut. A useful first target is **within 20 seconds**; this is a target, not a measured live promise.

Run the tests from `services/ai-worker` with `python3 -m unittest discover -s account_pilot -t .`. Set `FFMPEG` to the executable for the media integration tests if it is not on PATH.
