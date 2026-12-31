# Plan mode: explain the core of a plan

Use when someone asks for a video that explains a plan (計画の説明動画), e.g. agent-workflow's `@orch explain-video`.
The viewer should come away knowing **why, what changes, when it is done, and how the work is split** - not every detail.

## Steps

1. **Draft the scenes from the plan** (text cards, no screenshots needed):

   ```sh
   node <skill-dir>/scripts/plan-scenes.mjs --plan <docs/workflows/<plan_id>> --lang ja --out scenes.json
   ```

   It reads `plan.md` (and `task-plan.md` beside it) and makes 4-7 cards: title, 目的, 何を変えるか, 完了の条件,
   作業の流れ (tasks), 気をつけること (only if the plan has risks), ending. Headings are matched loosely; code blocks are skipped.
2. **Rewrite it for listeners.** The draft copies the plan's first points. Rewrite each card yourself:
   - one idea per card; body 2-3 short lines; plain words, no IDs, file paths or command names unless the viewer must type them
   - narration is spoken text: full sentences, about 15-25 seconds per card, the whole video 1.5-3 minutes
   - keep only what the plan says; do not add promises. If the plan is unclear, say so on the card instead of guessing
3. **Optional diagram.** If the plan has a flow (mermaid), a card may show it as an image: render it to PNG
   (e.g. the `markdown-pdf-mermaid` skill) and use a normal shot scene (`img`) for that card.
4. **Voice, durations, render, loudness, check** as in SKILL.md steps 4, 6-8 (voice with `voicevox.mjs`, one sentence at a time). No presenter (lip sync) for plan videos.
5. **Burn subtitles** from the narration, so the video works without sound (a media runner can redo them later from the SRT):

   ```sh
   node <skill-dir>/scripts/subtitles.mjs --scenes scenes.json --out plan.srt --burn render.mp4 plan.mp4
   ```

   Run it after `durations` (cue times come from each scene's frames). Check one frame per card: at most 2 lines, inside the frame, not over the card text.

## Keep out

- no personal data (addresses, phone numbers, real user data) - plans should not have it; drop it if they do
- no secrets, tokens or internal URLs on cards or in narration
- outputs (wav, mp4, png) stay in the scratch/work directory; never commit them
