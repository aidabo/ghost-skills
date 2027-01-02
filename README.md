# ghost-skills

Shared Codex skills for projects in the legacy workspace.

## Repository layout

Each installable skill lives in `skills/<skill-name>/` and has a `SKILL.md` entrypoint. Optional skill-specific files stay inside that package: `agents/openai.yaml` for UI metadata, `scripts/` for executable helpers, `references/` for focused guidance, `examples/` for sample inputs, or `assets/` for generated-output resources. Helper dependencies belong in that skill package’s own `package.json` and lockfile, not in consuming projects.

## Skills

- [`video-shotcraft`](skills/video-shotcraft/): The common video-planning and creation entrypoint for narrated/talking videos, screen explainers, and event recaps. It selects the existing specialized workflow and keeps a video's script, audio, subtitles, shot plan, assets, preview, and output together as one job.
- [`markdown-pdf-mermaid`](skills/markdown-pdf-mermaid/): Convert Markdown to PDFs with the bundled exporter, preserving Mermaid diagrams, including sequence diagrams.
- [`product-intro-video`](skills/product-intro-video/): Specialized Remotion workflow used by `video-shotcraft` for narrated screen and product videos. It remains available for explicit invocation.
- [`event-photo-video`](skills/event-photo-video/): Specialized photo-montage workflow used by `video-shotcraft` for event recaps. It remains available for explicit invocation.

- [`open-questions-sheet`](skills/open-questions-sheet/): Keep open questions and spec confirmations (確認したいこと) as a concrete Markdown list in docs with an Excel copy for answers (`--copy-to` the user's folder), and copy answers from the Excel back into the Markdown.

To add a skill, create a new package under `skills/`, validate its `SKILL.md`, and add it to this index.
