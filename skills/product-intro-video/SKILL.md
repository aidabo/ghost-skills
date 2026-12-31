---
name: product-intro-video
description: Make a narrated product or screen introduction video (紹介動画・画面の紹介動画・使い方の動画) with Remotion, including a cinematic whole-system-to-parts mode and a plan mode that explains the core of a plan (計画の説明動画). Use for app walkthroughs, workflow architecture explainers, onboarding or promo videos with screenshots, diagrams, VOICEVOX/TTS narration, optional BGM, and visual QA.
---

# Product intro video

Build a short vertical (or landscape) video that walks through real screens or a product architecture. For a workflow or system, use the cinematic mode: show the whole system diagram first, then reveal workspace, agents, orchestration, monitor/review, and checkpoint/resume parts, and finish by returning to the whole. Do not start with isolated implementation details when the viewer needs the system model first.

The screen mode uses one scenes JSON file. The cinematic mode may use a Remotion composition with typed scene data when diagrams and animated nodes are more useful than screenshots. Both modes share narration, optional BGM, loudness validation, and visual QA. Keep generated media in a scratch/public directory; never commit renders, screenshots, voices or face videos.

Locate this skill's directory from the loaded `SKILL.md`. Install its dependencies once with `npm install --prefix <skill-dir>` (they stay inside the skill, not the target project). Work in a scratch directory; never commit renders, screenshots, voices or face videos.

For a reproducible Remotion/Chrome/ffmpeg environment, use the bundled Dockerfile. It is generic and does not include Ghost API, S3, tenant, or job-worker code:

```bash
VIDEO_WORK_DIR=/absolute/path/to/video-work \
  docker compose -f <skill-dir>/docker-compose.yml run --rm remotion
```

`VIDEO_WORK_DIR` must contain `scenes.json`, `public/`, and optionally `out/`. The container mounts only that work directory. Set `UID` and `GID` when the host user is not uid/gid 1000 so the output remains writable. Build the image with `docker compose -f <skill-dir>/docker-compose.yml build`; CPU rendering is supported and no NVIDIA GPU is required. This bundled image supports the standard JSON-driven screen mode. A custom cinematic composition needs a separate image or runner that bundles its entrypoint and dependencies; do not assume a mounted TSX file can import the image's `/app/node_modules`.

## Steps

1. **Choose the visual mode.** Use screen mode for a UI walkthrough. Use plan mode to explain the core of a plan document (計画の説明動画): draft the cards with `scripts/plan-scenes.mjs`, then follow `references/plan-explainer.md`. Use cinematic mode for a system/workflow explanation; design the whole-system diagram before writing the part scenes. The scene order and audio must explain the same model. Detailed cinematic guidance: `references/cinematic.md`.
2. **Capture screens with Playwright (screen mode).** Log in, set the UI language, use a phone viewport (390x844 at device scale 3 gives 1170x2532 images), scroll and click to reach each state, and screenshot. Read credentials from a file or environment and never print them or put them in the conversation. Patterns and the click-before-shot helpers: `references/capture.md`.
3. **Write the scenes JSON or composition data.** In screen mode, one document holds size, language, theme and the scene list (image, kicker, title, body, narration, voice/face paths, pan). Schema and example: `references/scenes-json.md`, `examples/scenes.sample.json`. In cinematic mode, keep scene durations and text in one typed data array and derive the composition total from it.
4. **Narration to voice.** Use the project's TTS tool, or the local VOICEVOX Engine (`docker run -d --rm -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:cpu-ubuntu20.04-latest`) with `node <skill-dir>/scripts/voicevox.mjs --scenes scenes.json --public <dir> [--dict words.txt]`: it voices each sentence whole (never cut mid-sentence, so it sounds like a person talking), writes `voice/sN.wav` and the sentence times that `subtitles.mjs` uses. Put the text to read in `speech` (English names in katakana, same sentences as `narration`; spaces next to Japanese are dropped and "3 つ" becomes みっつ, because VOICEVOX pauses at spaces), and register those katakana words with their accent in `--dict` (`エージェント 3`) so they are not read sound by sound. Pick a speaker style deliberately; a low calm voice may need loudness normalisation and BGM ducking. For older viewers slow it slightly without changing pitch: `ffmpeg -i sN.wav -filter:a atempo=0.85 slow/sN.wav`.
5. **Optional presenter (lip sync).** Only with the pictured person's consent - ask, do not assume. Crop the face to a square (720x720) and run `node <skill-dir>/scripts/wan3-lipsync.mjs --image face.jpg --voice-dir slow --out-dir face` (preview; add `--apply` to pay).
6. **Play the correct audio and render.** In screen mode use `durations.mjs` and `render.mjs`. In cinematic mode render the Remotion composition after checking that the audio duration and total scene frames differ by no more than 0.1 seconds. If rendering stalls on a port check or cannot find Chrome, see `references/pitfalls.md`.
7. **Mix and normalise loudness.** Target approximately `-16 LUFS` and `-1.5 dBTP`. Keep narration in front with BGM ducking rather than only increasing gain. A final mix can be validated with `ffmpeg -af loudnorm=print_format=json`.
8. **Check before handing over.** Use `check-frames.mjs` for screen mode, or extract representative frames for cinematic mode. Open the sheet/frame and check hierarchy, clipping, CJK glyphs, diagram legibility, black frames, and audio scene boundaries. Persist a visual verdict when the environment uses visual QA. Report the file, length, loudness, and what was checked.

## Notes

- Remotion is not MIT: its license is free for individuals and small companies but needs a company license for larger for-profit organisations. Confirm it applies before using this for a client or a larger organisation.
- File names follow scene numbers (`voice/sN.wav`, `face/sN.mp4` for scene N); see `references/scenes-json.md`.
- Subtitles: do not burn them in by default. A media job can add them later per language, and burned text cannot be removed. Exception: plan mode burns them (`scripts/subtitles.mjs`), because plan videos are often watched without sound; the SRT is kept so a media runner can redo them.
- For quick iterations render a range: `--frames 0-299`.
- Costs, consent, tenant boundaries and environment pitfalls: `references/pitfalls.md`. Read it before step 3 the first time.
