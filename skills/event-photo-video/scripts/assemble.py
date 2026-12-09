#!/usr/bin/env python3
"""Assemble scene clips into one event video with a BGM segment (ffmpeg).

  assemble.py --size 1920x1080 --out out/event-1920x1080.mp4 --bgm bgm.wav --bgm-start 11.1 \
      --scene clips/1_photo.mp4,dur=5.3,fit=blurpad \
      --scene clips/2_sunset_h.mp4,dur=6 \
      --scene clips/3_coast_h.mp4,dur=6 \
      --scene clips/4_night_h.mp4,dur=6.4 --hold 0.7

Scene spec: PATH[,start=S][,dur=D][,fit=fill|blurpad][,crop=W:H:X:Y]
  fill    (default) scale to cover the frame and crop the middle
  blurpad centre the clip at full height on a blurred, darkened copy of itself
          (a tall clip in a wide frame)
  crop    crop the source first (pixels of the clip), e.g. to pick the part of a square clip

Rules this script keeps:
  - Scenes join with crossfades only. There is NO fade from or to black on the picture:
    the first and last scene are fully visible at the first and last frame.
  - --hold freezes the last frame (tpad clone) to let the ending breathe. Not black.
  - Audio only fades (in at the start, out at the end) and is normalised with a two-pass
    loudnorm to --lufs. H.264 CRF 18 + AAC 192k 48 kHz, faststart.
  - An existing output is moved to <out dir>/backup/ before writing, never overwritten.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

SHARPEN = "unsharp=5:5:0.4:5:5:0.0"


def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         check=True, capture_output=True, text=True).stdout.strip()
    return float(out)


def parse_scene(spec):
    parts = spec.split(",")
    scene = {"path": parts[0], "start": 0.0, "dur": None, "fit": "fill", "crop": None}
    for item in parts[1:]:
        if "=" not in item:
            raise SystemExit(f"bad scene option '{item}' in {spec}")
        k, v = item.split("=", 1)
        if k in ("start", "dur"):
            scene[k] = float(v)
        elif k == "fit":
            if v not in ("fill", "blurpad"):
                raise SystemExit(f"fit must be fill or blurpad: {spec}")
            scene[k] = v
        elif k == "crop":
            if not re.fullmatch(r"\d+:\d+:\d+:\d+", v):
                raise SystemExit(f"crop must be W:H:X:Y: {spec}")
            scene[k] = v
        else:
            raise SystemExit(f"unknown scene option '{k}' in {spec}")
    if not os.path.isfile(scene["path"]):
        raise SystemExit(f"no such clip: {scene['path']}")
    if scene["dur"] is None:
        scene["dur"] = probe_duration(scene["path"]) - scene["start"]
    return scene


def scene_filter(i, s, w, h, fps):
    head = f"[{i}:v]trim={s['start']}:{s['start'] + s['dur']},setpts=PTS-STARTPTS,fps={fps}"
    if s["crop"]:
        head += f",crop={s['crop']}"
    if s["fit"] == "fill":
        return (f"{head},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={w}:{h},{SHARPEN},setsar=1[s{i}]")
    return (f"{head},split[p{i}][q{i}];"
            f"[p{i}]scale={w}:{h}:force_original_aspect_ratio=increase:flags=bicubic,crop={w}:{h},"
            f"boxblur=30:3,eq=brightness=-0.06:saturation=0.85[bg{i}];"
            f"[q{i}]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,{SHARPEN}[fg{i}];"
            f"[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2,setsar=1[s{i}]")


def measure_loudness(bgm, start, total, lufs):
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-ss", str(start), "-t", f"{total:.3f}", "-i", bgm,
           "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]
    err = subprocess.run(cmd, check=True, capture_output=True, text=True).stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        raise SystemExit("loudnorm measurement failed")
    return json.loads(m.group(0))


def backup_existing(out):
    if not os.path.exists(out):
        return
    d = os.path.join(os.path.dirname(os.path.abspath(out)), "backup")
    os.makedirs(d, exist_ok=True)
    stem, ext = os.path.splitext(os.path.basename(out))
    base = f"{stem}-prev-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    dest = os.path.join(d, base + ext)
    n = 2
    while os.path.exists(dest):  # two runs in the same second must not overwrite a backup
        dest = os.path.join(d, f"{base}-{n}{ext}")
        n += 1
    shutil.move(out, dest)
    print("previous version kept:", dest)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--size", required=True, help="1920x1080 or 1080x1920")
    p.add_argument("--out", required=True)
    p.add_argument("--scene", action="append", required=True, help="repeat in order; see above")
    p.add_argument("--bgm", required=True)
    p.add_argument("--bgm-start", type=float, default=0.0, help="seconds into the BGM file")
    p.add_argument("--xfade", type=float, default=1.0, help="crossfade seconds (default 1)")
    p.add_argument("--hold", type=float, default=0.0, help="freeze the last frame this long (default 0)")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--lufs", type=float, default=-17.5)
    p.add_argument("--audio-fade-in", type=float, default=0.5)
    p.add_argument("--audio-fade-out", type=float, default=3.0)
    p.add_argument("--dry-run", action="store_true", help="print the ffmpeg command only")
    a = p.parse_args()

    w, h = (int(v) for v in a.size.lower().split("x"))
    scenes = [parse_scene(s) for s in a.scene]
    for s in scenes:
        if s["dur"] <= a.xfade:
            raise SystemExit(f"scene shorter than the crossfade: {s['path']}")
    total = sum(s["dur"] for s in scenes) - a.xfade * (len(scenes) - 1) + a.hold
    bgm_len = probe_duration(a.bgm)
    if a.bgm_start + total > bgm_len + 0.01:
        raise SystemExit(f"BGM too short: need {a.bgm_start + total:.2f}s, file has {bgm_len:.2f}s")

    parts = [scene_filter(i, s, w, h, a.fps) for i, s in enumerate(scenes)]
    label, t = "s0", scenes[0]["dur"]
    for i in range(1, len(scenes)):
        nxt = f"x{i}"
        parts.append(f"[{label}][s{i}]xfade=transition=fade:duration={a.xfade}:offset={t - a.xfade:.3f}[{nxt}]")
        label, t = nxt, t + scenes[i]["dur"] - a.xfade
    tail = f"tpad=stop_mode=clone:stop_duration={a.hold}," if a.hold > 0 else ""
    parts.append(f"[{label}]{tail}format=yuv420p[v]")  # no fade=t=in/out on the picture, by rule

    n = len(scenes)
    if a.dry_run:
        m = {"input_i": "<I>", "input_tp": "<TP>", "input_lra": "<LRA>", "input_thresh": "<T>",
             "target_offset": "<O>"}
    else:
        m = measure_loudness(a.bgm, a.bgm_start, total, a.lufs)
    fade_out_at = max(0.0, total - a.audio_fade_out)
    parts.append(
        f"[{n}:a]atrim={a.bgm_start}:{a.bgm_start + total:.3f},asetpts=PTS-STARTPTS,"
        f"loudnorm=I={a.lufs}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
        f"aresample=48000,afade=t=in:st=0:d={a.audio_fade_in},"
        f"afade=t=out:st={fade_out_at:.3f}:d={a.audio_fade_out}[a]")

    cmd = ["ffmpeg", "-loglevel", "error", "-y"]
    for s in scenes:
        cmd += ["-i", s["path"]]
    cmd += ["-i", a.bgm, "-filter_complex", ";\n".join(parts),
            "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(a.fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart"]

    print(f"{len(scenes)} scenes, total {total:.2f}s, {w}x{h}")
    if a.dry_run:
        print(" ".join(cmd + [a.out]))
        return
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    # write next to the output first; the previous version moves to backup/ only after ffmpeg succeeded
    stem, ext = os.path.splitext(a.out)
    tmp = f"{stem}.partial{ext}"
    try:
        subprocess.run(cmd + [tmp], check=True)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    backup_existing(a.out)
    os.replace(tmp, a.out)
    print("ok", a.out, "-> now run check.py on it")


if __name__ == "__main__":
    sys.exit(main())
