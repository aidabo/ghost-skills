#!/usr/bin/env python3
"""Check a finished event video before handing it over.

  check.py out/event-1920x1080.mp4 [--sheet out/contact/contact-1920x1080.jpg] [--frames-at 3,8,13,18]

Prints size, fps, duration, faststart, integrated loudness, and the brightness (YAVG,
signalstats; 16 = black in limited range) of the first and last 0.5 s. Exits 1 when the
start or the end is black (a fade from/to black), which this skill does not allow.
Also writes a contact sheet (8 frames) and full-size frames at the given seconds, so the
faces can be compared with the original photo.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def yavg_values(path, extra_in, seconds):
    cmd = ["ffmpeg", "-hide_banner", "-nostats"] + extra_in + ["-i", path, "-t", str(seconds),
           "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-an", "-f", "null", "-"]
    err = run(cmd).stderr
    return [float(v) for v in re.findall(r"lavfi\.signalstats\.YAVG=([\d.]+)", err)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video")
    p.add_argument("--sheet", help="contact sheet path (default: <video dir>/contact/contact-<name>.jpg)")
    p.add_argument("--frames-at", default="", help="comma-separated seconds for full-size frames")
    p.add_argument("--min-yavg", type=float, default=24.0,
                   help="fail when a frame in the first/last 0.5 s is darker than this (default 24)")
    a = p.parse_args()

    info = json.loads(run(["ffprobe", "-v", "error", "-show_entries",
                           "stream=codec_type,codec_name,width,height,r_frame_rate:format=duration",
                           "-of", "json", a.video]).stdout)
    dur = float(info["format"]["duration"])
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    print(f"video {v['width']}x{v['height']} {v['codec_name']} {v['r_frame_rate']} fps, {dur:.2f}s, audio={has_audio}")

    with open(a.video, "rb") as fh:
        head = fh.read(1 << 20)
    moov, mdat = head.find(b"moov"), head.find(b"mdat")
    print("faststart", "yes" if moov != -1 and (mdat == -1 or moov < mdat) else "NO")

    if has_audio:
        err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.video, "-af", "ebur128", "-f", "null", "-"]).stderr
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
        print("loudness", (m[-1] + " LUFS") if m else "?")

    first = yavg_values(a.video, [], 0.5)
    last = yavg_values(a.video, ["-sseof", "-0.5"], 0.5)
    print(f"start YAVG first={first[0]:.1f} min={min(first):.1f} | end YAVG last={last[-1]:.1f} min={min(last):.1f}")

    base = os.path.splitext(os.path.basename(a.video))[0]
    cdir = os.path.join(os.path.dirname(os.path.abspath(a.video)), "contact")
    sheet = a.sheet or os.path.join(cdir, f"contact-{base}.jpg")
    os.makedirs(os.path.dirname(os.path.abspath(sheet)), exist_ok=True)
    cols = 4 if int(v["width"]) >= int(v["height"]) else 8
    rows = 8 // cols
    tw = 480 if cols == 4 else 270
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", a.video, "-vf",
         f"fps={8 / dur:.5f},scale={tw}:-2,tile={cols}x{rows}", "-frames:v", "1", "-update", "1", sheet])
    print("sheet", sheet)
    for t in [x for x in a.frames_at.split(",") if x.strip()]:
        out = os.path.join(cdir, f"{base}-{float(t):g}s.jpg")
        run(["ffmpeg", "-loglevel", "error", "-y", "-ss", t, "-i", a.video, "-frames:v", "1", "-q:v", "2", out])
        print("frame", out)

    bad = [name for name, vals in (("start", first), ("end", last)) if min(vals) < a.min_yavg]
    if bad:
        print("FAIL: black at the", " and ".join(bad), "(no fade from/to black on the picture)")
        return 1
    print("OK: first and last scene are visible (no black)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
