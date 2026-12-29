#!/usr/bin/env node
// Excel の「答え」欄に書いてもらった答えを、Markdown の同じ No. の行の「答え」欄に写す。
// 正本は Markdown。Excel のほかの欄は写さない（質問の文は Markdown で直す）。
// 使い方: node scripts/answers-from-xlsx.mjs <questions.md> <answers.xlsx> [--write]
//   --write が無ければ、写す答えを見せるだけ（ファイルは変えない）
import { readFileSync, writeFileSync } from "node:fs";
import ExcelJS from "exceljs";
import { markdownCellOf, plainOf, rawCellsOf, tablesOf } from "./lib.mjs";

const textOf = (value) => {
  if (value == null) return "";
  if (typeof value === "object") {
    if (Array.isArray(value.richText)) return value.richText.map((part) => part.text).join("");
    if ("result" in value) return String(value.result ?? "");
    if ("text" in value) return String(value.text ?? "");
    if (value instanceof Date) return value.toISOString().slice(0, 10);
  }
  return String(value);
};

/** Excel のどのシートでも、見出しに「No.」と「答え」がある表から No. → 答え を集める */
export async function answersOf(xlsxPath) {
  const workbook = new ExcelJS.Workbook();
  await workbook.xlsx.readFile(xlsxPath);
  const answers = new Map();
  for (const sheet of workbook.worksheets) {
    const header = Array.from(sheet.getRow(1).values || [], textOf); // 先頭（0 番）は空
    const noCol = header.findIndex((cell) => cell.trim() === "No.");
    const answerCol = header.findIndex((cell) => cell.trim() === "答え");
    if (noCol < 1 || answerCol < 1) continue;
    sheet.eachRow((row, number) => {
      if (number === 1) return;
      const no = textOf(row.getCell(noCol).value).trim();
      const answer = textOf(row.getCell(answerCol).value).trim();
      if (no && answer) answers.set(no, answer);
    });
  }
  return answers;
}

/** Markdown の「答え」欄を、答えのある No. だけ書き換える。changes は変えた行 */
export function applyAnswers(markdown, answers) {
  const lines = markdown.split(/\r?\n/);
  const changes = [];
  for (const table of tablesOf(markdown)) {
    const noCol = table.header.findIndex((cell) => plainOf(cell) === "No.");
    const answerCol = table.header.findIndex((cell) => plainOf(cell) === "答え");
    if (noCol < 0 || answerCol < 0) continue;
    for (const row of table.rows) {
      const no = plainOf(row.cells[noCol] ?? "");
      if (!answers.has(no)) continue;
      const next = markdownCellOf(answers.get(no));
      if ((row.cells[answerCol] ?? "") === next) continue;
      const cells = rawCellsOf(lines[row.line]);
      while (cells.length <= answerCol) cells.push("");
      const before = cells[answerCol];
      cells[answerCol] = next;
      lines[row.line] = `| ${cells.join(" | ")} |`;
      changes.push({ no, before, after: next });
    }
  }
  return { markdown: lines.join("\n"), changes };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  const write = args.includes("--write");
  const [mdPath, xlsxPath] = args.filter((arg) => arg !== "--write");
  if (!mdPath || !xlsxPath) {
    console.error("使い方: node scripts/answers-from-xlsx.mjs <questions.md> <answers.xlsx> [--write]");
    process.exit(1);
  }
  const { markdown, changes } = applyAnswers(readFileSync(mdPath, "utf8"), await answersOf(xlsxPath));
  for (const change of changes) console.log(`${change.no}: 「${change.before}」→「${change.after}」`);
  if (changes.length === 0) console.log("写す答えはありません。");
  else if (write) {
    writeFileSync(mdPath, markdown);
    console.log(`${changes.length} 件を ${mdPath} に写しました。状態の欄と「決まったこと」は人が直してください。`);
  } else console.log(`（見せただけ。写すには --write）`);
}
