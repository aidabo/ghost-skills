---
name: event-photo-video
description: Make a short event video (イベントの短い動画・紹介動画・写真から動画) from one or two real event photos - DashScope qwen-image-2.0 stills of the same people in new scenes, wan2.7-i2v clips, and an ffmpeg cut in 1920x1080 and 1080x1920 with a BGM segment. Use for event pages, travel or party recaps, and any "make a video of these people from this photo" request. Not for app or screen walkthroughs (use product-intro-video).
---

# Event photo video

Turn an event photo into a 15-25 s video of 3-4 scenes: the real photo moving, then generated scenes of the same people (sunset deck, harbour, night...), joined by 1 s crossfades over an instrumental BGM segment. No narration, subtitles or logos. Two outputs with the same timing: landscape 1920x1080 (PC) and portrait 1080x1920 (phone).

Locate this skill's directory from the loaded `SKILL.md`. Scripts need Python 3 with Pillow and ffmpeg/ffprobe; no npm install. Narration, TTS and Remotion live in `product-intro-video`; this skill does not repeat them.

## Rules

- **Never start or end on black.** No fade from black at the head and no fade to black at the tail of the picture: the first and last scene are fully visible on the first and last frame. Fade the audio only. Holding the last frame (tpad clone, `--hold 0.7`) is fine. `scripts/check.py` measures the brightness (YAVG) of the first and last 0.5 s and fails on black.
- **Keep the previous version.** Before remaking anything, move the old file to `backup/` (`assemble.py` does this for its output). Put each job in `C:\temp\claude-pick\<content-date>\` (`/mnt/c/temp/claude-pick/<content-date>/`), with `stills/ clips/ prompts/ bgm/ contact/ scripts/ backup/` and a `README.txt`; rejected takes go to `_rejected/` with the reason in the name.
- **Keys stay inside the script.** `ds.py` reads `DASHSCOPE_API_KEY`/`QWEN_API_KEY` from the environment or an `--env-file`; never print, echo, log or write the value, and never paste it into prompts or files.
- **Send only the people who agreed.** Crop (`refs.py --keep`) or grey-paint (`paint_mask.py remove`) everyone else before any model call. Confirm the photo, the people and the BGM may be used, and write that in the README.
- **Generation is billed.** Check stills before making clips. Use `--dry-run` to see a request, estimate the cost first, and stay inside the budget the user gave.

## Steps

1. **Plan.** Pick 3-4 scenes and the time table (e.g. 0-5.3 / 4.3-10.3 / 9.3-15.3 / 14.3-20.7 with 1 s crossfades). Choose the BGM segment by measurement: instrumental only, starting on a phrase, ending before any voice. Details: `references/assembly.md`.
2. **References.** `scripts/refs.py --photo P --keep x0,y0,x1,y1 --face ... --face ... --out-dir work/` makes the cropped people image and a side-by-side face sheet (left = A). If a person to drop stands in the frame, remove them first: `references/photo-repair.md`.
3. **Stills.** `scripts/ds.py image --size 1664*928` (landscape) and `--size 928*1664` (portrait), two references (people crop, face sheet). Describe each person separately as A and B, fix age, glasses, hair and clothes, and use a negative that names the swaps you fear. Templates: `references/prompts.md`. Compare every still with the original face before going on.
4. **Clips.** `scripts/ds.py i2v --frame still.png --duration 5..7` per scene and format. Prompt for slow camera, no speaking, no close-up or orbit, same face; scene 1 uses the real photo (cropped or repaired) as the first frame.
5. **Assemble.** `scripts/assemble.py --size 1920x1080 ...` and `--size 1080x1920 ...` with the same scenes and BGM. It crossfades, holds the last frame if asked, normalises the BGM to about -17.5 LUFS and fades only the audio. Usage: `references/assembly.md`.
6. **Check.** `scripts/check.py out.mp4 --frames-at 3,8,13,18`: size, fps, faststart, loudness, first/last brightness, contact sheet. Open the sheet and frames and compare the faces with the photo (swapped A/B, glasses on the wrong person, younger or older, a third person). Write the README: files, time table, prompts, models, cost, what was rejected and why, and open issues.

Failures seen in real runs and their fixes: `references/pitfalls.md`.
