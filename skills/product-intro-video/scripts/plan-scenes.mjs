#!/usr/bin/env node
// Draft a scenes.json that explains the core of a plan (plan mode).
//
//   node plan-scenes.mjs --plan <dir-or-plan.md> [--lang ja] [--out scenes.json] [--landscape]
//
// Reads plan.md (and task-plan.md next to it, if any) and makes 4-7 text-only scenes:
// title -> purpose -> what changes -> done when -> tasks -> (risks) -> ending.
// Section headings are matched loosely (日本語 / English). The result is a draft: rewrite the
// titles, bodies and narration for listeners before voicing (see references/plan-explainer.md).
import fs from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const i = args.indexOf(name);
  return i >= 0 && args[i + 1] ? args[i + 1] : fallback;
};
const planArg = opt("--plan");
if (!planArg) {
  console.error("usage: plan-scenes.mjs --plan <dir-or-plan.md> [--lang ja] [--out scenes.json] [--landscape]");
  process.exit(64);
}
const planFile = fs.statSync(planArg).isDirectory() ? path.join(planArg, "plan.md") : planArg;
const taskFile = path.join(path.dirname(planFile), "task-plan.md");
const lang = opt("--lang", "ja");
const landscape = args.includes("--landscape");

// "## heading" -> lines under it (until the next ## heading)
function sections(text) {
  const out = [];
  let current = null;
  let fenced = false;                                   // code blocks (mermaid, commands) are not narrated
  for (const line of text.split("\n")) {
    if (/^\s*(```|~~~)/.test(line)) { fenced = !fenced; continue; }
    if (fenced) continue;
    const m = line.match(/^##\s+(.+?)\s*$/);
    if (m) { current = { heading: m[1], lines: [] }; out.push(current); continue; }
    if (current) current.lines.push(line);
  }
  return out;
}

// Plain short points from a section: list items first, else sentences; markdown and links removed.
function points(lines, max = 3, width = 34) {
  const clean = (s) => s.replace(/`([^`]*)`/g, "$1").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/\*\*|__|\*/g, "").replace(/^\s*(?:[-*+]|\d+[.)])\s+/, "").replace(/\|/g, " ").trim();
  lines = lines.filter((l) => !/^\s*#{1,6}\s/.test(l));   // ### sub-headings are not points
  const items = lines.filter((l) => /^\s*(?:[-*+]|\d+[.)])\s+/.test(l)).map(clean).filter(Boolean);
  const source = items.length ? items
    : lines.join(" ").split(/(?<=[。.!?！？])\s*/).map(clean).filter((s) => s && !s.startsWith("```"));
  return source.slice(0, max).map((s) => (s.length > width ? `${s.slice(0, width - 1)}…` : s));
}

const KEYS = {
  purpose: /目的|背景|goal|purpose|why|problem|課題/i,
  change: /やること|変更|scope|範囲|設計|design|workflow|方針|approach|内容/i,
  done: /acceptance|完了|受け入れ|成功|success|criteria|done/i,
  risk: /risk|リスク|注意|human boundary|人の判断/i,
};
const planText = fs.readFileSync(planFile, "utf8");
const all = sections(planText);
const find = (key) => all.find((s) => KEYS[key].test(s.heading));
const outsideFences = planText.split("\n").filter((l, i, a) =>
  a.slice(0, i).filter((x) => /^\s*(```|~~~)/.test(x)).length % 2 === 0 && !/^\s*(```|~~~)/.test(l)).join("\n");
const titleLine = (outsideFences.match(/^#\s+(.+)$/m) || [, path.basename(path.resolve(path.dirname(planFile)))])[1]
  .replace(/^plan\s*[:：]\s*/i, "");

const ja = lang.startsWith("ja");
const L = ja
  ? { kicker: ["目的", "何を変えるか", "完了の条件", "作業の流れ", "気をつけること"], end: "以上が計画の要点です", tasks: (n) => `${n} つの task で進めます` }
  : { kicker: ["Why", "What changes", "Done when", "Tasks", "Watch out"], end: "That is the plan",
      tasks: (n) => (n === 1 ? "1 task" : `${n} tasks`) };
// Join spoken points with one sentence mark each (no "。。" or ".." when a point already ends with one).
const stop = ja ? "。" : ". ";
const speak = (parts) => parts.map((p) => p.replace(/[。．.！？!?]+$/, "")).join(stop) + stop.trim();

const scenes = [{ type: "title", title: titleLine, body: ja ? "計画の要点" : "Plan in brief", narration: titleLine }];
const add = (kicker, lines) => {
  const p = points(lines);
  if (!p.length) return;
  scenes.push({ type: "title", kicker, title: kicker, body: p.join("\n"), narration: speak(p) });
};
for (const [i, key] of ["purpose", "change", "done"].entries()) {
  const s = find(key);
  if (s) add(L.kicker[i], s.lines);
}
if (fs.existsSync(taskFile)) {
  const tasks = sections(fs.readFileSync(taskFile, "utf8")).map((s) => s.heading);
  if (tasks.length) {
    const shown = tasks.slice(0, 5);
    scenes.push({ type: "title", kicker: L.kicker[3], title: L.tasks(tasks.length), body: shown.join("\n"),
      narration: speak([L.tasks(tasks.length), shown.join(ja ? "、" : ", ")]) });
  }
}
const risk = find("risk");
if (risk) add(L.kicker[4], risk.lines);
scenes.push({ type: "title", title: L.end, body: titleLine, narration: L.end });

const doc = {
  fps: 30, width: landscape ? 1920 : 1080, height: landscape ? 1080 : 1920, lang,
  theme: { paper: "#f7efe2", paper2: "#f3ead9", ink: "#3d3229", accent: "#a8502f", muted: "#7a6a5a" },
  numbered: true, source: path.relative(process.cwd(), planFile), scenes,
};
const out = opt("--out");
const json = `${JSON.stringify(doc, null, 2)}\n`;
if (out) fs.writeFileSync(out, json); else process.stdout.write(json);
console.error(`${scenes.length} scenes from ${planFile}${fs.existsSync(taskFile) ? " + task-plan.md" : ""} (draft: rewrite before voicing)`);
