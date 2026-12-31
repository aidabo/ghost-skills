#!/usr/bin/env node
// Narration to voice with a local VOICEVOX Engine, one sentence at a time, so it sounds like a person talking.
//
//   node voicevox.mjs --scenes scenes.json --public <dir> [--speaker 13] [--speed 1.1] [--gap 0.35]
//                     [--dict words.txt] [--url http://127.0.0.1:50021]
//
// For each scene: every sentence of `speech` (or `narration`) is voiced whole - never cut mid-sentence -
// and the sentences are joined with a short pause into voice/sN.wav. The scene gets `voice` and
// `sentences` ([{ start, end }] in seconds from the start of its voice), which subtitles.mjs uses so each
// subtitle shows while its sentence is spoken. `speech` is the text to read (e.g. English names in katakana)
// and must have the same sentences as `narration` (the subtitle text); otherwise narration is read (warned).
// The times are for voice/sN.wav as written; a scene with `face` (lip sync from slowed voice) does not use them.
//
// --dict: one word per line, "surface accent [pronunciation]" (katakana, accent = position of the
// high-to-low drop, 0 = flat), e.g. "エージェント 3". Registered words are read as one word with that accent
// instead of sound by sound. Run durations.mjs afterwards to set frames.
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import { isCjk, splitSentences } from "./subtitles.mjs";

// Text as it should be spoken: VOICEVOX makes a pause at every space ("CLI を" stops after CLI) and reads
// "3 つ" as さん・つ, so spaces go and small counts are written as words (みっつ, ひとつめ).
const TSU = ["", "ひと", "ふた", "みっ", "よっ", "いつ", "むっ", "なな", "やっ", "ここの"];
export function readable(text) {
  return String(text ?? "")
    .replace(/([1-9])\s*つ(目?)/g, (_, n, me) => `${TSU[n]}${n === "9" ? "" : "つ"}${me ? "め" : ""}`.replace("ここのめ", "ここのつめ"))
    // only spaces next to non-ASCII (Japanese etc.); "Hello world" keeps its space
    .replace(/(?<=[^\x00-\x7F])\s+|\s+(?=[^\x00-\x7F])/g, "");
}

// The text to read for each subtitle sentence: speech when it lines up with narration, else narration
// (with a warning, so a katakana reading is never dropped silently).
export function readings(scene, lang = "ja") {
  const cjk = isCjk(lang);
  const shown = splitSentences(scene.narration, cjk);
  const spoken = splitSentences(scene.speech, cjk);
  if (scene.speech && spoken.length !== shown.length) {
    console.error(`warning: speech has ${spoken.length} sentences, narration ${shown.length}: reading narration`);
  }
  return shown.map((text, i) => ({ text, read: readable(spoken.length === shown.length ? spoken[i] : text) }));
}

async function main() {
  const args = process.argv.slice(2);
  const arg = (name, def) => {
    const i = args.indexOf(`--${name}`);
    return i >= 0 ? args[i + 1] : def;
  };
  if (!arg("scenes") || !arg("public")) {
    console.error("usage: voicevox.mjs --scenes scenes.json --public <dir> [--speaker 13] [--speed 1.1] [--gap 0.35] [--dict words.txt] [--url URL]");
    process.exit(64);
  }
  const url = arg("url", process.env.VOICEVOX_URL ?? "http://127.0.0.1:50021");
  const speaker = arg("speaker", process.env.VOICEVOX_SPEAKER ?? "13");
  const speed = Number(arg("speed", "1.1"));
  const gap = Number(arg("gap", "0.35"));
  const file = path.resolve(arg("scenes"));
  const pub = path.resolve(arg("public"));
  const doc = JSON.parse(fs.readFileSync(file, "utf8"));
  const post = async (p, body) => {
    const res = await fetch(`${url}${p}`, { method: "POST", ...(body ? { body: JSON.stringify(body), headers: { "Content-Type": "application/json" } } : {}) });
    if (!res.ok) throw new Error(`${p.split("?")[0]}: HTTP ${res.status}`);
    return res;
  };

  if (arg("dict")) {
    for (const line of fs.readFileSync(arg("dict"), "utf8").split("\n")) {
      const [surface, accent, pronunciation = surface] = line.trim().split(/\s+/);
      if (!surface || surface.startsWith("#")) continue;
      const q = new URLSearchParams({ surface, pronunciation, accent_type: accent ?? "0", word_type: "PROPER_NOUN" });
      await post(`/user_dict_word?${q}`);
    }
  }

  const seconds = (p) => Number(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], { encoding: "utf8" }));
  fs.mkdirSync(path.join(pub, "voice", "parts"), { recursive: true });
  for (const [n, scene] of doc.scenes.entries()) {
    const parts = [];
    let t = 0;
    for (const [k, { read }] of readings(scene, doc.lang).entries()) {
      const query = await (await post(`/audio_query?speaker=${speaker}&text=${encodeURIComponent(read)}`)).json();
      Object.assign(query, { speedScale: speed, intonationScale: 1.15, prePhonemeLength: 0.1, postPhonemeLength: 0.1 });
      const wav = path.join(pub, "voice", "parts", `s${n + 1}_${k}.wav`);
      fs.writeFileSync(wav, Buffer.from(await (await post(`/synthesis?speaker=${speaker}`, query)).arrayBuffer()));
      const d = seconds(wav);
      parts.push({ wav, start: t, end: t + d });
      t += d + gap;
    }
    if (!parts.length) continue;
    const out = `voice/s${n + 1}.wav`;
    const inputs = parts.flatMap((p) => ["-i", p.wav]);
    const delays = parts.map((p, i) => `[${i}:a]adelay=${Math.round(p.start * 1000)}:all=1[a${i}];`).join("");
    const mix = `${parts.map((_, i) => `[a${i}]`).join("")}amix=inputs=${parts.length}:normalize=0`;
    execFileSync("ffmpeg", ["-hide_banner", "-loglevel", "error", "-y", ...inputs, "-filter_complex", delays + mix, "-ar", "48000", path.join(pub, out)]);
    scene.voice = out;
    scene.sentences = parts.map((p) => ({ start: +p.start.toFixed(3), end: +p.end.toFixed(3) }));
    console.error(`s${n + 1}: ${parts.length} sentences ${(t - gap).toFixed(1)}s`);
  }
  fs.writeFileSync(file, `${JSON.stringify(doc, null, 2)}\n`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === fs.realpathSync(process.argv[1])) {
  main().catch((e) => { console.error(String(e.message ?? e)); process.exit(1); });
}
