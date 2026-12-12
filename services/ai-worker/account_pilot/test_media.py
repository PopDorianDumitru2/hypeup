"""Run with FFMPEG=/path/to/ffmpeg python3 -m unittest account_pilot.test_media."""
import array
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from account_pilot.media import Capture, MediaError, RATE


FFMPEG = shutil.which(os.environ.get("FFMPEG", "ffmpeg"))


def run_ffmpeg(*args):
    return subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error",
                           "-y", *map(str, args)], stdout=subprocess.PIPE, check=True,
                          timeout=20).stdout


@unittest.skipUnless(FFMPEG, "FFmpeg not installed; set FFMPEG to exercise media integration")
class CaptureTests(unittest.TestCase):
    def test_cut_crosses_segments_before_producer_finishes(self):
        # Hold back the end of this TS until the first MP4 is playable. A test
        # which hands the recorder a complete file cannot prove that property.
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "source.ts"
            run_ffmpeg("-f", "lavfi", "-i", "testsrc2=size=128x96:rate=25",
                       "-f", "lavfi", "-i", "aevalsrc='0.6*sin(2*PI*880*t)*between(t,5,6)':s=48000",
                       "-t", 16, "-c:v", "libx264", "-preset", "ultrafast", "-g", 25,
                       "-bf", 0, "-c:a", "aac", "-muxdelay", 0, "-f", "mpegts", path)
            data = path.read_bytes()
            split = (len(data) * 3 // 4) // 188 * 188
            path.unlink()  # capture and rendering have only the pipe and private spool
            release_tail = threading.Event()
            readfd, writefd = os.pipe()

            def publish():
                with os.fdopen(writefd, "wb") as feed:
                    try:
                        feed.write(data[:split])
                        feed.flush()
                        if release_tail.wait(timeout=15):
                            feed.write(data[split:])
                    except BrokenPipeError:
                        pass

            out = Path(scratch) / "clip.mp4"
            with os.fdopen(readfd, "rb") as source, patch.object(sys, "stdin", source):
                with Capture("-", max_seconds=16, ffmpeg=FFMPEG, read_timeout=8) as cap:
                    writer = threading.Thread(target=publish, daemon=True)
                    writer.start()
                    seen = []
                    try:
                        for index, pcm in cap.blocks():
                            self.assertEqual(len(pcm), RATE * 2)
                            self.assertEqual(index, len(seen))
                            seen.append(index)
                            if index == 4:
                                with self.assertRaises(MediaError):
                                    cap.render(1, 8, out)
                            if index == 7:
                                cap.render(1, 8, out)
                                frames = run_ffmpeg("-i", out, "-map", "0:v", "-fps_mode", "passthrough",
                                                    "-f", "framemd5", "-")
                                self.assertEqual(sum(not line.startswith(b"#") for line in frames.splitlines()), 175)
                                # A source tone in [5,6) must land at [4,5) in this clip.
                                samples = array.array("h", run_ffmpeg("-i", out, "-map", "0:a", "-ac", 1,
                                                                     "-ar", RATE, "-f", "s16le", "-"))
                                if sys.byteorder != "little":
                                    samples.byteswap()
                                def rms(sec):
                                    group = samples[sec*RATE:(sec+1)*RATE]
                                    return math.sqrt(sum(x*x for x in group) / len(group))
                                self.assertGreater(rms(4), 5000)
                                self.assertLess(rms(2), 500)
                                self.assertTrue(writer.is_alive())
                                release_tail.set()
                        self.assertEqual(seen, list(range(16)))
                    finally:
                        release_tail.set()
                        writer.join(timeout=3)

    def test_missing_audio_and_stalled_input_fail_without_fabricated_blocks(self):
        with tempfile.TemporaryDirectory() as scratch:
            silent = Path(scratch) / "no-audio.mp4"
            run_ffmpeg("-f", "lavfi", "-i", "color=red:size=64x64:rate=25",
                       "-t", 2, "-c:v", "libx264", silent)
            with Capture(silent, ffmpeg=FFMPEG, max_seconds=3) as cap:
                with self.assertRaisesRegex(MediaError, "audio"):
                    next(cap.blocks())
        r, w = os.pipe()
        with os.fdopen(r, "rb") as source, os.fdopen(w, "wb"), patch.object(sys, "stdin", source):
            with Capture("-", ffmpeg=FFMPEG, max_seconds=5, read_timeout=.4) as cap:
                with self.assertRaisesRegex(MediaError, "Timed out"):
                    next(cap.blocks())

    def test_rejects_urls_without_echoing_credentials(self):
        for scheme in ("https", "http", "file"):
            with self.subTest(scheme=scheme):
                with self.assertRaises(MediaError) as exc:
                    Capture(f"{scheme}://example.invalid/input?credential=private-fixture", ffmpeg=FFMPEG)
                self.assertNotIn("private-fixture", str(exc.exception))
