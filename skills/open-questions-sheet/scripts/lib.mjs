// Markdown の表を読む・書く小さな道具（open-questions-sheet）。

/** 表の 1 行をセルに分ける（`\|` は区切りにしない）。太字・コードの印は外さずそのまま返す */
export function rawCellsOf(line) {
  const body = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return body.split(/(?<!\\)\|/).map((cell) => cell.trim());
}

/** Excel に出す文字（太字・コードの印を外し、`\|` を | に） */
export function plainOf(cell) {
  return cell.replace(/\\\|/g, "|").replace(/\*\*(.+?)\*\*/g, "$1").replace(/`([^`]*)`/g, "$1");
}

/** Markdown に戻す文字（| をエスケープ、改行は <br>） */
export function markdownCellOf(text) {
  return String(text ?? "").trim().replace(/\r?\n/g, "<br>").replace(/\|/g, "\\|");
}

export const isDivider = (cells) => cells.length > 0 && cells.every((cell) => /^:?-{3,}:?$/.test(cell));

/** 見出し（## / ###）ごとの表。lines は元の行番号を持つ */
export function tablesOf(markdown) {
  const out = [];
  let heading = "表";
  let current = null;
  markdown.split(/\r?\n/).forEach((line, index) => {
    const h = /^#{2,3}\s+(.+)$/.exec(line);
    if (h) {
      heading = h[1].trim();
      current = null;
      return;
    }
    if (!line.trim().startsWith("|")) {
      // 表の後の文（「確かめてほしいこと」など）も、その表に付ける（Excel だけで答えられるように）
      const last = out[out.length - 1];
      if (line.trim() && last && last.heading === heading) last.notes.push(line.trim());
      current = null;
      return;
    }
    const cells = rawCellsOf(line);
    if (isDivider(cells)) return;
    if (!current) {
      current = { heading, header: cells, rows: [], notes: [] };
      out.push(current);
      return;
    }
    current.rows.push({ line: index, cells });
  });
  return out;
}

/** Excel のシート名（31 字まで・使えない文字を外す・重ならない） */
export function sheetNameOf(heading, used) {
  const base = heading.replace(/[\\/?*[\]:]/g, "").trim() || "表";
  let name = base.slice(0, 31);
  for (let n = 2; used.has(name); n++) {
    const suffix = ` (${n})`;
    name = base.slice(0, 31 - suffix.length) + suffix;
  }
  used.add(name);
  return name;
}
