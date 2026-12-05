# Cinematic workflow explainer mode

Use this mode when the viewer cannot understand the product from isolated screens alone, especially for an agent workflow, orchestration system, or multi-pane tool.

## Narrative order

Use this default progression and adapt labels to the product:

1. **Title** — one promise, not a feature list.
2. **Whole system** — one diagram showing the main flow and boundaries.
3. **Workspace** — where configuration and sessions begin.
4. **Parts** — the workers, providers, or major modules.
5. **Control point** — orchestrator, command queue, approval, or mutation boundary.
6. **Observation** — monitor, status, review, or audit trail.
7. **Recovery** — checkpoint, detach/terminate, resume, or rollback.
8. **Return to whole** — repeat the value proposition with the complete diagram.

The narration should follow the same order. Mention concrete commands only after the architecture is visible. For an agent workflow, explain `interview`/`answer`/`assign`, `cross-review`, and tmux panes as parts of the flow rather than as unrelated commands.

## Remotion composition

- Prefer landscape 1920x1080 for architecture diagrams and terminal-style panels.
- Keep scene data in one array containing `frames`, `accent`, `title`, `body`, and a visual type; derive `durationInFrames` with `reduce`.
- Use `Sequence` per scene and `spring`/small `interpolate` movements for entry and emphasis. Keep code/terminal text mostly still; motion should establish hierarchy, not make logs hard to read.
- Use a dark background, one accent per subsystem, thin borders, restrained glow, and a visible diagram connection. Do not use private live terminal captures unless all paths, credentials, tokens, and user data have been redacted.
- Check that diagram labels do not collide with title/body text. Use a representative frame from the overview and from a detail scene before handing over.

## Voice and BGM

VOICEVOX Engine can be used locally through `/audio_query` followed by `/synthesis`. Keep the selected speaker ID in an environment variable; do not hardcode credentials or expose API keys. For a low, calm voice:

- measure the final mix; do not judge only by waveform peak;
- target about `-16 LUFS` and `-1.5 dBTP`;
- lower BGM and duck it while narration is active;
- validate that the final mix duration matches the composition duration within 0.1 seconds.

Do not commit generated `wav`, `mp3`, or `mp4` files. Document the supplied BGM source and license/usage conditions outside the skill when the source is not part of the repository.

## Safe capture and handoff

Prefer a synthetic diagram for the first pass. If real tmux screens are needed, create an isolated demo session/workspace, use redacted demo data, capture only the required panes, and terminate or remove the demo workspace after review. Keep Claude's renderer and other implementations in separate worktrees when comparing video approaches.
