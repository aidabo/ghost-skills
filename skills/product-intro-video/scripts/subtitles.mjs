#!/usr/bin/env node
// Subtitles from the narration in scenes.json (after `durations` has set each scene's frames).
//
//   node subtitles.mjs --scenes scenes.json --out video.srt [--burn in.mp4 out.mp4]
//
// Each scene's narration is cut into short cues (sentence by sentence, at most 2 lines) that share
// the scene's time in proportion to their length. --burn draws them into the video with ffmpeg
// (libass, Noto Sans CJK JP, bottom centre, outlined) so the plan video can be watched without sound.
// A media runner can later replace them (other language, other style) from the same SRT.
import fs from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

// Languages written without spaces get short lines (ko too: its glyphs are as wide as kana).
// Sentences, the same for every language: after 。！？, or after . ! ? followed by a space
// (Korean and English use periods; "v1.2" or "agent-workflow.md" has no space and stays whole),
// or after a half-width ! ? followed directly by Japanese text or an opening bracket ("本当!すごい",
// "本当!「すごい」"); not before a closing quote,
// bracket, … or — ("“Really!” he said." stays one sentence).
export const splitSentences = (text) => String(text ?? "").replace(/\s+/g, " ").trim()
  .split(/(?<=[。！？])|(?<=[.!?])\s+|(?<=[!?])(?=[^\x00-\x7F\p{Pe}\p{Pf}\p{Po}\p{Pd}\p{S}])/u).map((s) => (s ?? "").trim()).filter(Boolean);

export const isCjk = (lang) => /^(ja|zh|ko)/.test(lang ?? "ja");
const lineWidth_ = (cjk) => (cjk ? 22 : 40);   // characters per line that fit a 1080-wide frame at the burn size

// Sentences, then lines of at most `width` characters, then cues of at most 2 lines.
export function cues(text, cjk = true) {
  const lineWidth = lineWidth_(cjk);
  const sentences = splitSentences(text, cjk);
  const out = [];
  for (const sentence of sentences) {
    const lines = [];
    let rest = sentence;
    while (rest.length > lineWidth) {
      let cut = lineWidth;
      const breakAt = cjk ? Math.max(rest.lastIndexOf("、", lineWidth - 1), rest.lastIndexOf("，", lineWidth - 1))
        : rest.lastIndexOf(" ", lineWidth);
      if (breakAt > lineWidth / 2) cut = breakAt + 1;
      // never cut inside a latin word or number (e.g. "push"): move the cut to the word's start
      else if (cjk && /[A-Za-z0-9]/.test(rest[cut - 1] ?? "") && /[A-Za-z0-9]/.test(rest[cut] ?? "")) {
        let k = cut;
        while (k > 0 && /[A-Za-z0-9._-]/.test(rest[k - 1])) k -= 1;
        if (k > 0) cut = k;                      // only a word longer than a whole line is split
      }
      lines.push(rest.slice(0, cut).trim());
      rest = rest.slice(cut).trim();
    }
    if (rest) lines.push(rest);
    for (let i = 0; i < lines.length; i += 2) out.push(lines.slice(i, i + 2).join("\n"));
  }
  return out;
}

export const stamp = (seconds) => {
  const ms = Math.max(0, Math.round(seconds * 1000));
  const p = (n, w = 2) => String(n).padStart(w, "0");
  return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`;
};

// SRT text for a scenes document: cues share each scene's time and never cross into the next scene.
export function srt(doc) {
  const fps = doc.fps ?? 30;
  const cjk = isCjk(doc.lang);
  const blocks = [];
  let start = 0;
  for (const scene of doc.scenes ?? []) {
    const length = (scene.frames ?? 0) / fps;
    // Sentence times belong to voice/sN.wav; a face video plays its own (slowed) audio, so not there.
    if (!scene.face && Array.isArray(scene.sentences) && scene.sentences.length) {
      // voicevox.mjs timed each sentence: show its cues while it is spoken (voice starts after the lead-in).
      const voiceStart = start + (doc.presenter?.leadFrames ?? 10) / fps;
      const texts = splitSentences(scene.narration, cjk);
      texts.forEach((text, k) => {
        const time = scene.sentences[k];
        if (!time) return;
        const parts = cues(text, cjk);
        const chars = parts.reduce((n, c) => n + c.length, 0) || 1;
        let t = voiceStart + time.start;
        for (const part of parts) {
          const next = t + ((time.end - time.start) * part.length) / chars;
          blocks.push(`${blocks.length + 1}\n${stamp(t)} --> ${stamp(next)}\n${part}\n`);
          t = next;
        }
      });
      start += length;
      continue;
    }
    const parts = cues(scene.narration, cjk);
    const total = parts.reduce((n, c) => n + c.length, 0);
    // Leave a little air at both ends so a cue never spans the cut between cards.
    const pad = Math.min(0.3, length / 10);
    let t = start + pad;
    const per = (length - 2 * pad) / Math.max(1, total);
    for (const part of parts) {
      const next = t + per * part.length;
      if (next > t) blocks.push(`${blocks.length + 1}\n${stamp(t)} --> ${stamp(next)}\n${part}\n`);
      t = next;
    }
    start += length;
  }
  return blocks.join("\n");
}

function main() {
  const args = process.argv.slice(2);
  const opt = (name) => {
    const i = args.indexOf(name);
    return i >= 0 ? args[i + 1] : undefined;
  };
  const scenesFile = opt("--scenes");
  const outFile = opt("--out");
  if (!scenesFile || !outFile) {
    console.error("usage: subtitles.mjs --scenes scenes.json --out video.srt [--burn in.mp4 out.mp4]");
    process.exit(64);
  }
  const doc = JSON.parse(fs.readFileSync(scenesFile, "utf8"));
  const text = srt(doc);
  fs.writeFileSync(outFile, text);
  console.error(`${text ? text.split("\n\n").length : 0} cues -> ${outFile}`);
  const width = lineWidth_(isCjk(doc.lang));
  const burn = args.indexOf("--burn");
  if (burn >= 0) {
    const [input, output] = args.slice(burn + 1, burn + 3);
    if (!input || !output) {
      console.error("--burn needs <in.mp4> <out.mp4>");
      process.exit(64);
    }
    // libass scales fonts by video height / 288: pick the size that fits `width` characters on one line.
      // px per character: fit `width` characters across, but on a wide frame stay at 4.5% of the height.
    const W = doc.width ?? 1080, H = doc.height ?? 1920;
    const px = Math.min(W / (width + 2), H * 0.045);
    const size = Math.max(6, Math.round(px * (288 / H) * 1.4));  // libass scales by height / 288; 1.4 measured
    const style = `FontName=Noto Sans CJK JP,FontSize=${size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00202020,`
      + "BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=24";
    const srt = outFile.replace(/\\/g, "/").replace(/:/g, "\\:").replace(/'/g, "\\'");
    const run = spawnSync("ffmpeg", ["-y", "-hide_banner", "-loglevel", "error", "-i", input,
      "-vf", `subtitles='${srt}':force_style='${style}'`, "-c:a", "copy", output], { stdio: "inherit" });
    if (run.status !== 0) process.exit(run.status ?? 1);
    console.error(`burned -> ${output}`);
  }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === fs.realpathSync(process.argv[1])) main();
