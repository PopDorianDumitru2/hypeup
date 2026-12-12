"""Watch a direct publisher feed, replay an operator recording or run the synthetic demo."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

from .media import Capture, MediaError
from .demo_source import build_demo
from .speech import CTASelector, SpeechError
from .selector import PeakSelector, pcm16le_dbfs

PACK = Path(__file__).resolve().parents[3] / "docs" / "pillar-1" / "stage-rehearsal.zip"
KINDS = {"demo": "synthetic replay", "replay": "recording replay", "live": "live feed"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def publish(output, state):
    temp = output / ".session.tmp"
    temp.write_text(json.dumps(state, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(output / "session.json")


def run(args, source, state, words):
    output = args.output
    selector = (PeakSelector() if args.detect == "peak" else
                CTASelector(mode=args.mode, provider="deepgram" if args.deepgram else "replay",
                            replay_words=words, phrase=args.phrase, language=args.language))
    with Capture(source, max_seconds=args.seconds, ffmpeg=args.ffmpeg,
                 realtime=args.pace, read_timeout=args.read_timeout) as capture:
        for start, block in capture.blocks():
            if start != state["analyzed_seconds"]:
                raise RuntimeError("Non-contiguous media clock. Start a new session.")
            state["analyzed_seconds"] = start + 1
            if start == 0 or (start + 1) % 3 == 0:
                state["status"] = "receiving"
                publish(output, state)
            if args.detect == "peak":
                cut = selector.feed(pcm16le_dbfs(block))
                matches = [] if cut is None else [{"start_sec":cut[0], "end_sec":cut[1], "kind":"acoustic_peak",
                                                   "reason":"Audio level rose above the recent baseline"}]
            else:
                matches = [dict(c, kind="spoken_cta", reason="Matched a spoken call to action")
                           for c in selector.feed(start, block)]
            for candidate in matches:
                lo, hi = candidate["start_sec"], candidate["end_sec"]
                name = f"candidate-{len(state['candidates'])+1:02d}.mp4"
                # render() publishes atomically; review.py serves only completed manifest entries.
                capture.render(lo, hi, output / name)
                candidate.update(file=name, review="unreviewed", available_at_utc=now())
                state["candidates"].append(candidate)
                publish(output, state)
                print(f"{state['source_mode']}: {lo:g}–{hi:g}s → {name}", flush=True)
                if len(state["candidates"]) >= 3:
                    return


def parse():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for mode, label in KINDS.items():
        cmd = sub.add_parser(mode, help=label)
        cmd.add_argument("--output", type=Path, required=True, help="new directory for clips and session.json")
        cmd.add_argument("--seconds", type=int, default=120, choices=range(1, 601), metavar="1..600",
                         help="maximum media seconds inspected in this session")
        cmd.add_argument("--ffmpeg", default="ffmpeg")
        cmd.add_argument("--read-timeout", type=int, default=30, metavar="SECONDS")
        cmd.add_argument("--detect", choices=("cta", "peak"), default="cta")
        cmd.add_argument("--language", choices=("multi", "en", "ro"), default="ro")
        cmd.add_argument("--phrase", help="optional exact 2–14 word call to action to look for")
        cmd.add_argument("--deepgram", action="store_true",
                         help="explicitly send small audio windows to Deepgram Nova-3 for transcription")
        if mode != "demo":
            cmd.add_argument("--account", required=True, help="public account identifier supplied by the operator")
        if mode != "live":
            cmd.add_argument("--pace", action="store_true", help="replay at the original speed")
        else:
            cmd.set_defaults(pace=False)
            cmd.add_argument("--media-stdin", required=True, action="store_true",
                             help="read the creator-controlled MPEG-TS capture from stdin")
        if mode == "replay":
            cmd.add_argument("--file", required=True, type=Path)
            cmd.add_argument("--words", type=Path, help="explicitly labeled rehearsal transcript JSON")
    args = p.parse_args()
    if not 1 <= args.read_timeout <= 120:
        p.error("--read-timeout must be 1..120 seconds")
    if args.detect == "peak" and (args.deepgram or args.phrase or getattr(args, "words", None)):
        p.error("speech options apply only to --detect cta")
    if args.detect == "cta" and args.mode == "live" and not args.deepgram:
        p.error("live CTA detection requires --deepgram; no replay labels are accepted")
    if args.detect == "cta" and args.mode == "replay" and bool(args.words) == args.deepgram:
        p.error("for replay CTA detection choose either --words or --deepgram")
    return args


def main():
    args = parse()
    if not shutil.which(args.ffmpeg):
        print("FFmpeg not found. Install FFmpeg or supply --ffmpeg PATH.", file=sys.stderr)
        return 2
    account = getattr(args, "account", None)
    if account is not None and (not account.strip() or len(account) > 128 or
                                not all(c.isprintable() for c in account) or "://" in account or "?" in account):
        print("Use a public handle or channel ID as --account, not a media URL.", file=sys.stderr)
        return 2
    try:
        args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    except OSError:
        print("Cannot create output directory. Choose a new writable path.", file=sys.stderr)
        return 2
    state = {"source_mode": KINDS[args.mode], "account_label": account, "status": "opening",
             "started_at_utc": now(), "analyzed_seconds": 0, "candidates": []}
    publish(args.output, state)
    try:
        words = None
        with tempfile.TemporaryDirectory(prefix="hypeup-demo-") as td:
            if args.mode == "live":
                source = "-"
            elif args.mode == "replay":
                source = str(args.file.resolve(strict=True))
                if args.words:
                    if args.words.stat().st_size > 2_000_000:
                        raise ValueError("Transcript too large.")
                    words = json.loads(args.words.read_text(encoding="utf-8"))
            elif args.detect == "cta":
                source, scripted = build_demo(Path(td), args.ffmpeg, args.phrase, args.language)
                words = None if args.deepgram else scripted
            else:
                source = str(Path(td) / "festival-fixture.mp4")
                with zipfile.ZipFile(PACK) as z, z.open("festival-fixture.mp4") as src, open(source, "wb") as dst:
                    shutil.copyfileobj(src, dst)
            run(args, source, state, words)
        if state["analyzed_seconds"] == 0:
            raise ValueError("No media.")
        state["status"] = "completed"
        return 0
    except KeyboardInterrupt:
        state["status"] = "stopped"
        return 130
    except (SpeechError, MediaError) as err:
        state["status"] = "source_or_render_error"
        print(str(err), file=sys.stderr)  # safe, fixed diagnostics from our adapters
        return 1
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile):
        # Signed URLs, ffmpeg argv and platform response bodies must stay out of persisted logs.
        state["status"] = "source_or_render_error"
        print("Session failed. Check the source, audio/video tracks and FFmpeg. Existing candidates remain available.",
              file=sys.stderr)
        return 1
    finally:
        state["finished_at_utc"] = now()
        publish(args.output, state)
        print(f"{state['source_mode']}: {state['status']}, {len(state['candidates'])} candidates; {args.output}/session.json",
              flush=True)


if __name__ == "__main__":
    sys.exit(main())
