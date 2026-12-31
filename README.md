# ghost-skills

Shared Codex skills for projects in the legacy workspace.

## Repository layout

Each installable skill lives in `skills/<skill-name>/` and has a `SKILL.md` entrypoint. Optional skill-specific files stay inside that package: `agents/openai.yaml` for UI metadata, `scripts/` for executable helpers, `references/` for focused guidance, `examples/` for sample inputs, or `assets/` for generated-output resources. Helper dependencies belong in that skill package’s own `package.json` and lockfile, not in consuming projects.

## Skills

- [`markdown-pdf-mermaid`](skills/markdown-pdf-mermaid/): Convert Markdown to PDFs with the bundled exporter, preserving Mermaid diagrams, including sequence diagrams.
- [`event-photo-video`](skills/event-photo-video/): Make a short event video from real photos: same people in new scenes (qwen-image-2.0 stills, wan2.7-i2v clips), ffmpeg cut in 1920x1080 and 1080x1920 over a BGM segment, never starting or ending on black.
- [`product-intro-video`](skills/product-intro-video/): Make a narrated screen-introduction video (紹介動画) from app screenshots with Remotion, optional Wan3 lip-sync presenter, loudness normalisation and a frame check. Plan mode drafts a short video that explains the core of a plan (`scripts/plan-scenes.mjs`).

- [`open-questions-sheet`](skills/open-questions-sheet/): Keep open questions and spec confirmations (確認したいこと) as a concrete Markdown list in docs with an Excel copy for answers (`--copy-to` the user's folder), and copy answers from the Excel back into the Markdown.

To add a skill, create a new package under `skills/`, validate its `SKILL.md`, and add it to this index.
