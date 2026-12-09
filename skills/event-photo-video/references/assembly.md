# Assembly, BGM and checks

## Time table

Scenes overlap by the crossfade (1 s). Total = sum of scene lengths - crossfades + hold. Two examples that were delivered:

| scenes | lengths (s) | starts (s) | hold | total |
|---|---|---|---|---|
| photo, sunset, harbour, night | 5.3, 6, 6, 6.4 | 0, 4.3, 9.3, 14.3 | 0 | 20.7 |
| photo, toast, walk, dusk | 7, 5, 5, 6 | 0, 6, 10, 14 | 0.7 | 20.7 |

Use the same table for landscape and portrait so one BGM segment fits both.

## assemble.py

```
python3 <skill-dir>/scripts/assemble.py --size 1920x1080 --out <job>/event-1920x1080.mp4 \
  --bgm <job>/bgm/segment_raw.wav --hold 0.7 \
  --scene <job>/clips/1_photo_h.mp4,dur=7 \
  --scene <job>/clips/2_toast_h.mp4,dur=5 \
  --scene <job>/clips/3_walk_h.mp4,dur=5 \
  --scene <job>/clips/4_dusk_h.mp4,dur=6
```

Repeat with `--size 1080x1920` and the `_v` clips. Scene options: `start=`, `dur=`, `fit=fill|blurpad`, `crop=W:H:X:Y`.

- `fit=fill` (default): scale to cover, crop the middle, lanczos plus a light unsharp. Right for clips made in the target aspect (about 1.5x upscale).
- `fit=blurpad`: the clip at full height in the middle, on a blurred, darkened copy of itself. For a tall photo clip in the landscape video when you did not widen the photo.
- `crop=`: crop the source first, e.g. a 540x960 window from a 960x960 square clip for portrait (`crop=540:960:210:0`), or a 9:16 part of a 3:4 photo clip.
- `--bgm-start` cuts the segment out of a longer file; `--audio-fade-in 0.5 --audio-fade-out 3` are the defaults.
- There is no option for a picture fade from or to black, on purpose. The ending can breathe with `--hold` (the last frame frozen) and the audio fade.
- The output is H.264 High CRF 18 (preset slow), AAC 192k 48 kHz, 30 fps, `+faststart`. About 20-28 MB for 20 s.
- If the output exists it is moved to `<out dir>/backup/<name>-prev-<time>.mp4` first.
- `--dry-run` prints the ffmpeg command.

The BGM is normalised in two passes (`loudnorm` measured on the exact segment, then applied with `linear=true`, TP -1.5). Expect -17 to -18 LUFS integrated after the fades; check the number with `check.py`.

## Choosing the BGM segment

Decide by measurement, not by ear alone (the agent cannot listen):

- RMS every 0.1 s shows where the singing starts (a sudden rise) and short gaps between phrases:
  `ffmpeg -i bgm.wav -af "aresample=48000,asetnsamples=n=4800:p=0,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level" -f null - 2>&1 | grep -E "pts_time|RMS_level"`
- For a screen recording, also look at frames: lyrics subtitles mark the voice; skip lock-screen or notification frames and the silence where playback was moved.
- Start on a phrase just after a short dip; end before the voice comes in, ideally where the music softens.
- Keep `segment_raw.wav` (only cut) in `bgm/`. Record the source, the seconds used and that the user confirmed the music may be used.

## check.py

```
python3 <skill-dir>/scripts/check.py <job>/event-1920x1080.mp4 --frames-at 3,8,13,18
```

Prints size, fps, duration, faststart, integrated loudness, and the brightness of the first and last 0.5 s:

```
start YAVG first=128.2 min=127.0 | end YAVG last=57.3 min=57.3
OK: first and last scene are visible (no black)
```

YAVG is the mean luma (signalstats); 16 is black in limited range. A fade from black gives `first=16.0`, a fade to black ends near 16-17; the check fails below 24 (`--min-yavg`). Night scenes stay well above that (55-60 measured). It also writes `contact/contact-<name>.jpg` (8 frames) and full frames at the given seconds.

Manual one-off measurement of a single frame, if needed:

```
ffmpeg -i out.mp4 -vf "select=eq(n\,0),signalstats,metadata=print:key=lavfi.signalstats.YAVG" -frames:v 1 -f null -
ffmpeg -sseof -0.1 -i out.mp4 -vf "signalstats,metadata=print:key=lavfi.signalstats.YAVG" -f null -
```

Then open the sheet and frames: likeness against the photo, A/B not swapped, no third person, no text or logos, scene order and crossfades right.
