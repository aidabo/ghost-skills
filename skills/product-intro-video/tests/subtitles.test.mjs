import test from "node:test";
import assert from "node:assert/strict";
import { cues, srt, stamp } from "../scripts/subtitles.mjs";

const times = (text) => [...text.matchAll(/(\d\d):(\d\d):(\d\d),(\d\d\d) --> (\d\d):(\d\d):(\d\d),(\d\d\d)/g)]
  .map((m) => [0, 4].map((o) => +m[1 + o] * 3600 + +m[2 + o] * 60 + +m[3 + o] + +m[4 + o] / 1000));

test("cues: one per sentence, long ones wrapped at 22 (ja) or 40 (en) and kept to 2 lines", () => {
  assert.deepEqual(cues("短い文です。次の文です。"), ["短い文です。", "次の文です。"]);
  const long = cues("この計画では、会議の資料を毎年ゼロから作らず、去年の資料をもとに作れるようにします。それから先も同じ形で続けられるように、手順を残します。");
  for (const cue of long) {
    assert.ok(cue.split("\n").length <= 2, cue);
    for (const line of cue.split("\n")) assert.ok(line.length <= 22, line);
  }
  const en = cues("This plan lets the meeting papers start from last year's copy instead of an empty page. Two tasks.", false);
  assert.equal(en.at(-1), "Two tasks.");                    // 3 lines -> 2 cues, then the next sentence
  for (const line of en[0].split("\n")) assert.ok(line.length <= 40, line);
});

test("srt: cues stay inside their own scene and a short cue is not dropped", () => {
  const doc = { fps: 30, lang: "ja", scenes: [
    { frames: 300, narration: "とても長い説明の文がここにあり、時間のほとんどを使います。はい。" },
    { frames: 90, narration: "以上です。" },
    { frames: 60 },
  ] };
  const text = srt(doc);
  assert.match(text, /\nはい。\n/);                       // short cue kept
  assert.match(text, /\n以上です。\n/);
  const [a, b, c] = times(text);
  assert.ok(a[0] >= 0 && a[1] <= b[0] && b[1] <= 10, "first scene ends by 10 s");
  assert.ok(c[0] >= 10 && c[1] <= 13, "second scene is 10-13 s");
  assert.equal(times(text).length, 3);                      // the scene without narration adds nothing
});

test("a latin word is not cut in the middle of a japanese line", () => {
  const [cue] = cues("指摘があれば作者の agent が直して push し、また自動でレビューされます。");
  assert.ok(cue.split("\n").some((line) => /\bpush\b/.test(line)), cue);
});

test("a long latin word early in the line moves to the next line whole", () => {
  const lines = cues("設定は agent-workflow-config に書きます。")[0].split("\n");
  assert.ok(lines.some((line) => line.includes("agent-workflow-config")), lines.join("|"));
  const long = cues("x".repeat(30) + "。")[0].split("\n");  // a word longer than a line is the only one split
  assert.equal(long[0].length, 22);
});

test("srt: with voicevox sentence times, each cue shows while its sentence is spoken", () => {
  const doc = { fps: 30, lang: "ja", presenter: { leadFrames: 0 }, scenes: [
    { frames: 300, narration: "はじめの文です。次の文です。", sentences: [{ start: 1, end: 3 }, { start: 5, end: 6 }] },
    { frames: 60, narration: "以上。", sentences: [{ start: 0.5, end: 1.5 }] },
  ] };
  const text = srt(doc);
  assert.match(text, /00:00:01,000 --> 00:00:03,000\nはじめの文です。/);
  assert.match(text, /00:00:05,000 --> 00:00:06,000\n次の文です。/);
  assert.match(text, /00:00:10,500 --> 00:00:11,500\n以上。/);    // second scene starts at 10 s
});

test("voicevox readings: speech is read when its sentences line up with narration", async () => {
  const { readings } = await import("../scripts/voicevox.mjs");
  assert.deepEqual(readings({ narration: "Claude です。終わり。", speech: "クロードです。終わり。" }).map((r) => r.read), ["クロードです。", "終わり。"]);
  assert.deepEqual(readings({ narration: "A です。B です。", speech: "エーです。" }).map((r) => r.read), ["Aです。", "Bです。"]);
});

test("english sentences split at periods, so speech lines up and is read", async () => {
  const { readings } = await import("../scripts/voicevox.mjs");
  const r = readings({ narration: "Hello world. Goodbye now.", speech: "Hello world. Good bye now." }, "en");
  assert.deepEqual(r.map((x) => x.read), ["Hello world.", "Good bye now."]);
});

test("korean and japanese sentences both split", async () => {
  const { splitSentences } = await import("../scripts/subtitles.mjs");
  assert.deepEqual(splitSentences("안녕하세요. 반갑습니다."), ["안녕하세요.", "반갑습니다."]);
  assert.deepEqual(splitSentences("v1.2 を使います。次です！"), ["v1.2 を使います。", "次です！"]);
  assert.deepEqual(splitSentences("本当!すごい?はい。"), ["本当!", "すごい?", "はい。"]);
  assert.deepEqual(splitSentences("What?!Really"), ["What?!Really"]);
  assert.deepEqual(splitSentences("“Really!” he said."), ["“Really!” he said."]);   // closing quote stays
  assert.deepEqual(splitSentences("本当!…すごい!」と言う。"), ["本当!…すごい!」と言う。"]);       // … and a closing bracket stay
  assert.deepEqual(splitSentences("本当!「すごい」"), ["本当!", "「すごい」"]);         // an opening bracket starts the next
});

test("voicevox reads without pauses at spaces and says small counts as words", async () => {
  const { readable } = await import("../scripts/voicevox.mjs");
  assert.equal(readable("CLI を 3 つ 使います。"), "CLIをみっつ使います。");
  assert.equal(readable("1 つ目、2つ目、9 つ目。"), "ひとつめ、ふたつめ、ここのつめ。");
  assert.equal(readable("4 つ。"), "よっつ。");
  assert.equal(readable("9 つ。5つ。"), "ここのつ。いつつ。");
  assert.equal(readable("Hello world. agent workflow を使う。"), "Hello world. agent workflowを使う。");
});

test("srt: a face scene ignores voice sentence times", () => {
  const doc = { fps: 30, lang: "ja", presenter: { leadFrames: 0 }, scenes: [
    { frames: 300, face: "face/s1.mp4", narration: "顔の場面です。", sentences: [{ start: 4, end: 5 }] }] };
  assert.doesNotMatch(srt(doc), /00:00:04,000/);
});

test("stamp: hours, minutes, seconds and milliseconds", () => {
  assert.equal(stamp(0), "00:00:00,000");
  assert.equal(stamp(3723.0456), "01:02:03,046");
});

test("korean is wrapped like japanese", () => {
  assert.equal(srt({ fps: 30, lang: "ko", scenes: [{ frames: 300, narration: "가".repeat(30) + "." }] }).split("\n")[2].length, 22);
});
