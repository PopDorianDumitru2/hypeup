#!/usr/bin/env python3
"""Loopback live-clipping experiment. Python 3.9+ and FFmpeg with libx264/AAC."""
import argparse
import array
import csv
import json
import math
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time

FPS = 25
RATE = 48000
UNIT = 4  # seconds; synthetic keyframes every second
START, END = 3.2, 10.8
FLASHES = (4.6, 8.6)
SIZE = "160x96"


def ff(binary, *args, stdout=subprocess.PIPE, **kwargs):
    return subprocess.run([binary, "-hide_banner", "-nostdin", "-loglevel", "error",
                           "-y", *map(str, args)], check=True, stdout=stdout, **kwargs).stdout


def fixture(binary, path, tone, testsrc):
    # Time-varying picture, two simultaneous synchronized flashes and tone bursts.
    on = "+".join(f"between(t,{t},{t+0.15})" for t in FLASHES)
    band = f"drawbox=x=0:y=0:w=16:h=16:color=black:t=fill,drawbox=x=0:y=0:w=16:h=16:color=white:t=fill:enable='{on}'"
    # The top strip encodes the source frame number; survives the lossy H.264 export.
    band += ",drawbox=x=24:y=0:w=72:h=8:color=black:t=fill"
    for bit in range(9):
        band += (f",drawbox=x={24+8*bit}:y=0:w=8:h=8:color=white:t=fill:"
                 f"enable='mod(floor(n/{2**bit}),2)'")
    ff(binary, "-f", "lavfi", "-i", f"{testsrc}=size={SIZE}:rate={FPS}",
       "-f", "lavfi", "-i", f"aevalsrc='0.6*sin(2*PI*{tone}*t)*({on})':s={RATE}",
       "-t", 16, "-vf", band, "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast",
       "-g", FPS, "-keyint_min", FPS, "-sc_threshold", 0, "-bf", 0, "-c:a", "aac",
       "-muxdelay", 0, "-muxpreload", 0, "-f", "mpegts", path)


def frame_hashes(binary, path):
    out = ff(binary, "-i", path, "-map", "0:v:0", "-an", "-fps_mode", "passthrough", "-f", "framemd5", "-").decode()
    return [line.rsplit(",", 1)[-1].strip() for line in out.splitlines() if line and line[0] != "#"]


def onsets(values, threshold):
    return [i for i, val in enumerate(values) if val > threshold and (i == 0 or values[i-1] <= threshold)]


def decode_with_times(binary, path, *args):
    # Keep both tracks on the MP4's presentation clock, including any initial offset.
    r = subprocess.run([binary, "-hide_banner", "-nostdin", "-loglevel", "info", "-copyts",
                        "-i", str(path), *args, "-"], check=True, capture_output=True)
    pts = [float(x) for x in re.findall(rb"\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:\s*([-+\deE.]+)", r.stderr)]
    return r.stdout, pts, r.stderr


def verify_export(binary, path):
    roi, video_pts, _ = decode_with_times(binary, path, "-an", "-vf", "crop=96:8:0:0,format=gray,showinfo",
                                         "-fps_mode", "passthrough", "-f", "rawvideo")
    frame_size = 96*8
    brightness, frame_ids = [], []
    for start in range(0, len(roi), frame_size):
        row = roi[start+96*4:start+96*5]
        brightness.append(row[4])
        frame_ids.append(sum((row[28+8*bit] > 150) << bit for bit in range(9)))
    assert frame_ids == list(range(round(START*FPS), round(END*FPS))), frame_ids
    assert len(video_pts) == len(frame_ids)
    assert all(abs(v-i/FPS) < 0.0001 for i, v in enumerate(video_pts)), video_pts
    audio, audio_pts, log = decode_with_times(binary, path, "-vn", "-af", "ashowinfo", "-ac", "1",
                                             "-ar", str(RATE), "-f", "s16le")
    counts = [int(x) for x in re.findall(rb"\bnb_samples:(\d+)", log)]
    assert len(counts) == len(audio_pts) and counts
    assert all(abs(b-a-count/RATE) < 0.0001 for a, b, count in zip(audio_pts, audio_pts[1:], counts))
    pcm = array.array("h")
    pcm.frombytes(audio)
    if sys.byteorder != "little":
        pcm.byteswap()
    block = RATE//100  # 10 ms windows
    energy = [math.sqrt(sum(x*x for x in pcm[i:i+block])/block) for i in range(0, len(pcm), block)]
    optical = [video_pts[i] for i in onsets(brightness, 150)]
    acoustic = [audio_pts[0]+i/100 for i in onsets(energy, 4000)]
    assert len(optical) == len(acoustic) == len(FLASHES), (optical, acoustic)
    assert len(brightness) == round((END-START)*FPS), len(brightness)
    errors = [round(1000*(a-v)) for v, a in zip(optical, acoustic)]
    assert all(abs(v - (mark-START)) <= 1.01/FPS for v, mark in zip(optical, FLASHES)), optical
    assert max(map(abs, errors)) <= 50, errors
    return {"frames": len(brightness), "source_frame_ids_in_order": [frame_ids[0], frame_ids[-1]],
            "flash_onsets_s": optical, "beep_minus_flash_ms": errors}


def register(db, epoch, seq):
    with db:
        cur = db.execute("insert or ignore into seen values(?,?,?,?)", ("stage", epoch, seq, "fixture-v1"))
    return cur.rowcount == 1


def pieces(epoch, start, end):
    # No fabricated continuous segment across a publisher restart.
    if start[0] != end[0] or start[0] != epoch:
        raise ValueError("source discontinuity; trim or wait for backfill")
    return list(range(math.floor(start[1]/UNIT), math.ceil(end[1]/UNIT)))


def epoch_run(binary, root, sock, epoch, realtime, inject_reset):
    d = root / f"epoch-{epoch}"
    d.mkdir()
    raw = d / "fixture.ts"
    fixture(binary, raw, 880 if epoch == 0 else 550, "testsrc2" if epoch == 0 else "testsrc")
    want = pieces(epoch, (epoch, START), (epoch, END))
    # Both senders connect over TCP on loopback. A fresh connection has a fresh epoch.
    # Accept in Python so the port can be kernel-assigned without a probe/start race.
    argv = [binary, "-hide_banner", "-nostdin", "-loglevel", "error", "-y"]
    if realtime:
        argv += ["-re"]
    send = subprocess.Popen(argv + ["-i", str(raw), "-map", "0", "-c", "copy", "-flush_packets", "1",
                            "-muxdelay", "0", "-f", "mpegts", f"tcp://127.0.0.1:{sock.getsockname()[1]}"])
    seg = subprocess.Popen([binary, "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
                            "-probesize", "512k", "-analyzeduration", "500000", "-f", "mpegts",
                            "-i", "pipe:0", "-map", "0", "-c", "copy",
                            "-f", "segment", "-segment_time", str(UNIT), "-segment_list", "closed.csv",
                            "-segment_list_type", "csv", "-segment_list_flags", "+live",
                            "-segment_format", "mpegts", "-reset_timestamps", "0", "part-%03d.ts"],
                           cwd=d, stdin=subprocess.PIPE)
    errors = []
    first_packet = []
    reset_at = []
    def feed():
        try:
            with sock.accept()[0] as conn, seg.stdin:
                while True:
                    data = conn.recv(65536)
                    if not data:
                        break
                    if not first_packet:
                        first_packet.append(time.monotonic())
                    if inject_reset and time.monotonic() - first_packet[0] >= 14:
                        # Interrupt the live connection while the upstream encoder is still sending.
                        conn.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
                        reset_at.append(time.monotonic())
                        break
                    seg.stdin.write(data)
        except Exception as exc:
            errors.append(str(exc))
    relay = threading.Thread(target=feed, daemon=True)
    relay.start()

    def finished():
        f = d / "closed.csv"
        if not f.exists():
            return set()
        return {row[0] for row in csv.reader(f.read_text().splitlines())
                if len(row) == 3 and row[0].endswith(".ts")}

    deadline = time.monotonic()+45
    dbfile = root / "jobs.sqlite"
    try:
        names = {f"part-{i:03d}.ts" for i in want}
        while not names <= finished():
            if seg.poll() is not None or time.monotonic() >= deadline or errors:
                raise RuntimeError(f"segments unavailable: {sorted(finished())}; relay errors: {errors}")
            time.sleep(0.05)
        ready = time.monotonic()
        with sqlite3.connect(dbfile) as db:
            db.execute("create table if not exists seen(cam,epoch,seq,ver,primary key(cam,epoch,seq,ver))")
            assert all(register(db, epoch, i) for i in want)
        db.close()
        # Duplicate completion notices after a fresh DB connection must be no-ops.
        with sqlite3.connect(dbfile) as db:
            assert not any(register(db, epoch, i) for i in want)
        db.close()
        # MPEG-TS bytes can be joined only within this codec/timebase/continuity epoch.
        joined = d / "joined.ts"
        with joined.open("wb") as out:
            for i in want:
                with (d / f"part-{i:03d}.ts").open("rb") as part:
                    shutil.copyfileobj(part, out)
        clip = d / "cut.mp4"
        ff(binary, "-i", joined, "-vf",
           f"trim=start_frame={round(START*FPS)}:end_frame={round(END*FPS)},setpts=PTS-STARTPTS",
           "-af", f"atrim=start={START}:end={END},asetpts=PTS-STARTPTS", "-c:v", "libx264",
           "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-r:v", str(FPS), "-fps_mode:v", "cfr",
           "-c:a", "aac", "-movflags", "+faststart", clip)
        exported = time.monotonic()
        producer_active = send.poll() is None
        ver = verify_export(binary, clip)
        original = frame_hashes(binary, raw)
        received = frame_hashes(binary, joined)
        assert len(received) >= round(END*FPS) and received == original[:len(received)], len(received)
        relay.join(25)
        sender_rc = send.wait(timeout=5)
        if relay.is_alive() or errors or (sender_rc != 0) != inject_reset or seg.wait(timeout=5):
            raise RuntimeError(f"relay or FFmpeg failed: {errors}")
        result = {"epoch": epoch, "segment_ids": want, "source_prefix_frames_identical": len(received),
                  "duplicate_notices_ignored": len(want), **ver}
        if realtime:
            # First packet + source time is an approximation, not an encoder wall clock.
            result.update({"clip_closed_before_sender_exit": producer_active,
                           "first_packet_to_segments_s": round(ready-first_packet[0], 3),
                           "segments_to_local_mp4_s": round(exported-ready, 3)})
        if inject_reset:
            assert reset_at
            result.update({"receiver_reset_after_s": round(reset_at[0]-first_packet[0], 3),
                           "interrupted_sender_status": sender_rc})
        return result
    finally:
        for proc in (send, seg):
            if proc.poll() is None:
                proc.kill()
            proc.wait()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ffmpeg", default=os.getenv("FFMPEG", "ffmpeg"))
    p.add_argument("--realtime", action="store_true", help="pace each 16 s sender; report local timings")
    p.add_argument("--drop", action="store_true", help="with --realtime, reset the first TCP connection after 14 s")
    args = p.parse_args()
    if not shutil.which(args.ffmpeg):
        p.error("FFmpeg not found; install it or pass --ffmpeg /path/to/ffmpeg")
    if not __debug__:
        p.error("this rehearsal uses assertions; run Python without -O")
    if args.drop and not args.realtime:
        p.error("--drop needs --realtime so the sender is still transmitting")
    ver = ff(args.ffmpeg, "-version").decode().splitlines()[0]
    with tempfile.TemporaryDirectory(prefix="hypeup-rehearsal-") as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        sock.settimeout(10)
        results = []
        for epoch in range(2):
            if epoch:
                time.sleep(1)  # deliberately disconnect; next encoder starts from time zero
            results.append(epoch_run(args.ffmpeg, Path(temp), sock, epoch, args.realtime, args.drop and epoch == 0))
        try:
            pieces(0, (0, 14), (1, 2))
        except ValueError:
            rejected = True
        else:
            raise AssertionError("unsafe clip crossed a publisher restart")
        print(json.dumps({"ffmpeg": ver, "paced": args.realtime, "cross_epoch_cut_rejected": rejected,
                          "epochs": results}, indent=2))


if __name__ == "__main__":
    main()
