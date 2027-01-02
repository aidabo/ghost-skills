---
name: video-shotcraft
description: Plan and create short videos from a script, screenshots, photos, or footage. Use for narrated explainers, talking videos, screen walkthroughs, product introductions (紹介動画・画面の紹介動画・使い方の動画), plan explainers (計画の説明動画), cinematic system explainers, and event recaps (イベントの短い動画・写真から動画); choose the visual workflow that fits the source material and keep script, audio, subtitles, shots, and render in one job.
---

# Video shotcraft

Turn a video idea into a reviewable shot plan, then produce a finished video with the appropriate existing workflow in this repository. Use this skill as the common entrypoint; keep the specialized scripts and detailed guidance in `product-intro-video` and `event-photo-video`.

## Make one saved job

Keep the work for one video under one stable job ID. Save the brief, chat-edited script and its revisions, scene/shot plan, asset references, voice settings and audio, subtitle text and timings, avatar mode, preview, render settings, output files, and current status together. Preserve previous approved versions when edits invalidate generated material. Do not copy private media into the skill package. A project page can map these records to its own storage; a local job can use a layout such as:

```text
<job-id>/
  job.json                 # brief, revisions, mode, status, dependencies/stale flags
  scenes.json              # confirmed narration and scene inputs
  public/voice/             # generated or supplied narration
  public/face/              # approved presenter clips
  public/images/            # job-owned copies or references, subject to privacy rules
  out/                      # preview, approved render, SRT, render metadata
```

For a workspace project page, the job should be resumable after leaving the page. A script change marks dependent audio, subtitles, lip-sync, and render outputs stale; a subtitle-only edit marks the render stale; changing a visual asset marks only affected scene previews and renders stale. Show which outputs need regeneration before running a paid or long-running step.

## Choose the visual workflow

- **Narrated or talking video, product intro, screenshots, diagrams:** use `../product-intro-video/SKILL.md` and its Remotion scripts. Read its `references/scenes-json.md` for scene data and `references/pitfalls.md` before the first render.
- **Plan explainer:** when the request is a plan explanation (計画の説明動画), use the product workflow's `references/plan-explainer.md` and `scripts/plan-scenes.mjs`. Keep this distinct from a cinematic system explainer.
- **Cinematic system/workflow explainer:** when the viewer needs the whole system and its parts explained, use the product workflow's `references/cinematic.md` and its custom Remotion composition guidance.
- **Event/travel/party montage from real people in photos, without narration:** use `../event-photo-video/SKILL.md`; read its `references/assembly.md`, `references/prompts.md`, and `references/pitfalls.md` as needed.
- **Narrated video with real photos or footage:** use the shared shot plan, then check the selected renderer's supported scene inputs. The product-intro screen template accepts screenshots and still images; do not assume it accepts arbitrary video clips. The event-photo assembler is designed for music-only montages and does not provide narration/subtitles. For a hybrid, use a custom Remotion composition or an explicitly designed FFmpeg mix, then verify narration, subtitles, BGM, and clip timing together.

Do not force every video through the same renderer. Reuse the matching package and preserve its file layout and validation steps.

### Package layout requirement

The common entrypoint delegates to these sibling skill packages. Install or check out `video-shotcraft`, `product-intro-video`, and `event-photo-video` together under the same `skills/` directory so the relative paths above resolve. If a specialized package is absent, do not invent its scripts or claim that the workflow is runnable; ask for that package to be installed or choose a supported alternative.

## Talking-video workflow

1. **Shape the brief in chat.** Ask for the audience, purpose, language, target length, format, source materials, and desired tone only when not already clear. Draft a spoken script in short, natural sentences. Keep the current draft and revisions in the job; let the person edit and confirm the wording before producing dependent media.
2. **Create a shot plan.** Split the confirmed script into scenes with narration, visible material, on-screen title, subtitle-safe area, and approximate duration. Match each visual to the sentence being spoken. Prefer supplied photos, footage, and screenshots when they explain the subject better than decoration.
3. **Choose the avatar mode.** Offer `none`, `full`, or `intro-outro`. For the product workflow's `scenes.json`, `none` omits `presenter.still` and scene `face`; `full` sets `presenter.still` and generates `face` for each narration scene; `intro-outro` sets `presenter.still` and generates `face` only on the opening and closing scenes. With `none`, use voice, subtitles, and real/illustrative material only. Avatar and real material may appear together. Generate lip-sync only for scenes that will show it.
4. **Make audio and subtitles.** Use the person's recording or the selected TTS workflow. Keep sentence-level audio aligned with script segments. Use Whisper or another transcription tool for transcript and subtitle timing; it does not generate mouth motion. Let the person edit subtitle text and breaks without regenerating unchanged audio. Save SRT as a separate file by default; burn subtitles into the video only when explicitly requested. Plan mode is the documented exception and burns subtitles for silent viewing while retaining SRT. If a presenter is visible, review subtitle placement and adjust it to avoid covering the presenter.
5. **Generate optional presenter media.** Use a person's image only with that person's consent. Show the selected image, target scenes, provider, and estimated cost before a paid generation request. Do not call a paid provider until the user explicitly starts that generation. Treat generated lip-sync video as a separate dependent asset, not as Whisper output.
6. **Preview and render.** Compose visuals, narration, subtitles, optional presenter, and BGM. Check sentence timing, clipping, subtitle legibility, scene changes, black frames, language glyphs, and audio loudness. Render a preview before the final output and keep the output in the same job.
7. **Human review and delivery.** Let the person approve the complete preview and choose export settings. Save the approved MP4 and relevant subtitle file, render metadata, and completion state to the job. Do not publish or send the video automatically.

## Cross-cutting checks

- Before model calls, confirm rights/consent for people, source media, music, and generated likeness. Follow the selected workflow's privacy and cost checks.
- Keep API keys in the environment or approved secret store. Never put secrets in prompts, job metadata, logs, or saved artifacts.
- For vertical short video, use 1080×1920 unless the brief asks for another size. Keep titles and subtitles inside platform-safe areas.
- When a script changes, identify and regenerate only dependent audio, subtitle timing, lip-sync, and render outputs. The product workflow skips existing `face/sN.mp4` files on reruns; move or remove the stale affected clip in the job's working directory before regenerating it, then verify the new clip against its narration.
- Report the output path, duration, format, audio/subtitle checks, and any unresolved issues.
