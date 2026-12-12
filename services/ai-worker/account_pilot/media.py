"""Bounded capture from a local recording or creator-supplied MPEG-TS stdin.

One FFmpeg ingest reads the original once, making seekable two-second local
segments. Detection PCM is decoded only from *closed* segments, so detection
and rendering see the same recording. Times are session-relative (not UTC or
provider recording time); start a new session after a publisher reconnect.
Raw TS inputs assume a continuous timestamp timeline, not gap reconstruction.
"""
import csv
import math
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

FPS = 25
RATE = 16000
SEGMENT_SECONDS = 2


class MediaError(RuntimeError):
    """Safe-to-display media error. No provider URLs or FFmpeg command lines."""


class Capture:
    """Use once as a context manager. Temporary media is removed on exit."""

    def __init__(self, source, *, max_seconds=120, ffmpeg="ffmpeg", realtime=False,
                 read_timeout=30):
        if isinstance(max_seconds, bool) or not isinstance(max_seconds, int) or not 1 <= max_seconds <= 14400:
            raise MediaError("Capture length must be an integer from 1 to 14400 seconds.")
        if not isinstance(read_timeout, (int, float)) or not math.isfinite(read_timeout) or read_timeout <= 0:
            raise MediaError("Read timeout must be a positive number of seconds.")
        self.ffmpeg = shutil.which(os.fspath(ffmpeg))
        if not self.ffmpeg:
            raise MediaError("FFmpeg not found; supply an executable with libx264 and AAC.")
        self.ffmpeg = os.path.abspath(self.ffmpeg)
        self.source = os.fspath(source)
        self.piped = self.source == "-"
        if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", self.source) or self.source.startswith("//"):
            raise MediaError("URLs are not accepted; use a local file or trusted MPEG-TS stdin.")
        if not self.piped:
            path = Path(self.source).expanduser()
            if not path.is_file():
                raise MediaError("Local source is not a regular file.")
            self.source = str(path.resolve())
        self.limit = max_seconds
        self.timeout = read_timeout
        self.realtime = realtime
        self._tmp = self._proc = None
        self._used = False
        self._iterated = False
        self._segments = []
        self._list_offset = 0
        self.available_seconds = 0

    def __enter__(self):
        if self._used:
            raise MediaError("A capture session may only be opened once.")
        self._used = True
        self._tmp = tempfile.TemporaryDirectory(prefix="hypeup-capture-")
        self._dir = Path(self._tmp.name)
        command = [self.ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
        source = self.source
        if self.piped:
            # The operator explicitly pipes a locally authorized recording or
            # capture into this process. A stalled producer hits the same
            # closed-media deadline; bounded sessions close their read handle.
            source = "pipe:0"
            command += ["-f", "mpegts", "-protocol_whitelist", "pipe"]
        else:
            command += ["-protocol_whitelist", "file",
                        "-format_whitelist", "mov,matroska,webm,mpegts,avi,flv,mpeg,ogg"]
            if self.realtime:
                command += ["-re"]
        # Normalize both streams to a common session clock. Fixed audio frames
        # of 40 ms match the video grid, including at segment boundaries.
        command += ["-i", source, "-t", str(self.limit), "-map", "0:v:0", "-map", "0:a:0",
                    "-vf", "fps=25:start_time=0,scale=w='min(iw,1280)':h='min(ih,1280)':"
                    "force_original_aspect_ratio=decrease:force_divisible_by=2,format=yuv420p",
                    "-af", "aresample=48000:async=1:first_pts=0,asetnsamples=n=1920:p=0",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "5M", "-bufsize", "10M", "-g", "50",
                    "-keyint_min", "50", "-sc_threshold", "0", "-bf", "0",
                    "-c:a", "pcm_s16le", "-ac", "2", "-shortest", "-f", "segment",
                    "-reference_stream", "v:0", "-segment_time", str(SEGMENT_SECONDS),
                    "-segment_list", "closed.csv", "-segment_list_type", "csv",
                    "-segment_list_flags", "+live", "-reset_timestamps", "1",
                    "-segment_format", "matroska", "part-%06d.mkv"]
        try:
            self._proc = subprocess.Popen(command, cwd=self._dir, stdin=sys.stdin if self.piped else subprocess.DEVNULL,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            self.close()
            raise MediaError("Could not start FFmpeg capture.") from None
        return self

    def _closed(self):
        listing = self._dir / "closed.csv"
        try:
            with listing.open("rb") as f:
                f.seek(self._list_offset)
                data = f.read()
        except FileNotFoundError:
            return []
        # FFmpeg's unbounded CSV list appends and flushes completed rows.
        # Leave a partial row for the next read, and never rescan old rows.
        newline = data.rfind(b"\n") + 1
        if not newline:
            return []
        self._list_offset += newline
        rows = csv.reader(data[:newline].decode("ascii").splitlines())
        result = []
        for seq, row in enumerate(rows, len(self._segments)):
            expected = f"part-{seq:06d}.mkv"
            if len(row) != 3 or row[0] != expected:
                raise MediaError("Unexpected recording manifest; cannot establish media time.")
            try:
                start, end = float(row[1]), float(row[2])
            except ValueError:
                raise MediaError("Invalid recording timestamps.") from None
            if (not all(map(math.isfinite, (start, end))) or end <= start
                    or abs(start - seq * SEGMENT_SECONDS) > .001
                    or end - start > SEGMENT_SECONDS + .001):
                raise MediaError("Unexpected source discontinuity; start a new session.")
            result.append((self._dir / expected, start, end))
        return result

    def _run_local(self, args, *, timeout, stdout=subprocess.PIPE):
        try:
            proc = subprocess.run([self.ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error",
                                   *list(map(str, args))], stdin=subprocess.DEVNULL,
                                  stdout=stdout, stderr=subprocess.DEVNULL, timeout=timeout, check=False)
        except (OSError, subprocess.TimeoutExpired):
            raise MediaError("FFmpeg could not finish processing the local recording.") from None
        if proc.returncode:
            raise MediaError("FFmpeg could not process the local recording.")
        return proc.stdout

    def blocks(self):
        """Yield (start_sec, 32,000 PCM bytes) for each complete session second."""
        if self._proc is None or self._iterated:
            raise MediaError("Open one capture and iterate its blocks once.")
        self._iterated = True
        pending = bytearray()
        deadline = time.monotonic() + self.timeout
        while True:
            # Read return code first; a successful process has flushed the final
            # manifest. If it exits during this poll the next poll sees its status.
            state = self._proc.poll()
            for item in self._closed():
                path, start, end = item
                pcm = self._run_local(["-i", path, "-map", "0:a:0", "-ar", RATE,
                                       "-ac", "1", "-f", "s16le", "pipe:1"],
                                      timeout=self.timeout)
                # Detect media gaps instead of shifting subsequent detections.
                samples = round((end - start) * RATE)
                if abs(len(pcm) // 2 - samples) > 1:
                    # At EOF the input may end between video frames. Only emit
                    # complete seconds shared by both tracks, never pad silence.
                    if end - start >= SEGMENT_SECONDS - .001:
                        raise MediaError("Recorded audio and video durations disagree.")
                pending.extend(pcm[:samples * 2])
                self._segments.append(item)
                while len(pending) >= RATE * 2 and self.available_seconds < self.limit:
                    packet = bytes(pending[:RATE * 2])
                    del pending[:RATE * 2]
                    at = self.available_seconds
                    self.available_seconds += 1
                    yield at, packet
                deadline = time.monotonic() + self.timeout
            if state is not None:
                if state != 0 or not self.available_seconds:
                    raise MediaError("Capture failed; a decodable video track and at least one second of audio are required.")
                return
            if time.monotonic() >= deadline:
                self.close()
                raise MediaError("Timed out waiting for closed media; capture stopped.")
            time.sleep(.05)

    def render(self, start_sec, end_sec, output_path):
        """Render [start,end) from recorded media, on the 25 fps session grid."""
        if self._proc is None:
            raise MediaError("Render before leaving the capture context.")
        if (not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (start_sec, end_sec))
                or not 0 <= start_sec < end_sec <= self.available_seconds
                or any(abs(v * FPS - round(v * FPS)) > .00001 for v in (start_sec, end_sec))):
            raise MediaError("Cut must use available session time on the 25 fps grid.")
        parts = [row for row in self._segments if row[1] < end_sec and row[2] > start_sec]
        if not parts or parts[0][1] > start_sec or parts[-1][2] < end_sec:
            raise MediaError("Cut crosses unavailable source media.")
        destination = Path(output_path)
        if not destination.parent.is_dir():
            raise MediaError("Export directory does not exist.")
        # Private manifest references only filenames generated by this recorder.
        with tempfile.NamedTemporaryFile(dir=self._dir, suffix=".ffconcat", mode="w",
                                         encoding="ascii") as listing:
            listing.write("ffconcat version 1.0\n")
            for path, a, b in parts:
                listing.write(f"file '{path.name}'\nduration {b-a:.6f}\n")
            listing.flush()
            first = round((start_sec - parts[0][1]) * FPS)
            last = first + round((end_sec - start_sec) * FPS)
            # Destination is linked atomically without overwriting an existing file.
            with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".hypeup-export-") as scratch:
                output = Path(scratch) / "export.mp4"
                self._run_local(["-f", "concat", "-safe", "1", "-protocol_whitelist", "file",
                                 "-i", listing.name, "-map", "0:v:0", "-map", "0:a:0",
                                 "-vf", f"trim=start_frame={first}:end_frame={last},setpts=PTS-STARTPTS",
                                 "-af", f"atrim=start_sample={first*1920}:end_sample={last*1920},asetpts=PTS-STARTPTS",
                                 "-r:v", str(FPS), "-fps_mode:v", "cfr", "-c:v", "libx264", "-preset", "veryfast",
                                 "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                                 "-movflags", "+faststart", output],
                                timeout=max(30, (end_sec - start_sec) * 5), stdout=subprocess.DEVNULL)
                try:
                    os.link(output, destination)
                except FileExistsError:
                    raise MediaError("Export already exists; choose a new output path.") from None
        return destination

    def close(self):
        proc, self._proc = self._proc, None
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if self._tmp is not None:
            self._tmp.cleanup()
            self._tmp = None

    def __exit__(self, *_):
        self.close()
