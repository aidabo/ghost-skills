#!/usr/bin/env node
// 確認したいことの Markdown の表を Excel にする。見出し（## / ###）ごとに 1 シート。正本は Markdown。
// 使い方: node scripts/md-to-xlsx.mjs <questions.md> [out.xlsx] [--copy-to <folder>]...
//   --copy-to: できた Excel を、そのフォルダにも同じ名前でコピーする（人が開く場所。何回でも書ける）
import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import path from "node:path";
import ExcelJS from "exceljs";
import { plainOf, sheetNameOf, tablesOf } from "./lib.mjs";

export async function writeWorkbook(markdown, output) {
  const tables = tablesOf(markdown);
  const workbook = new ExcelJS.Workbook();
  const used = new Set();
  for (const table of tables) {
    const rows = [table.header, ...table.rows.map((row) => row.cells)].map((cells) => cells.map(plainOf));
    const sheet = workbook.addWorksheet(sheetNameOf(table.heading, used), { views: [{ state: "frozen", ySplit: 1 }] });
    rows.forEach((row) => sheet.addRow(row));
    const header = sheet.getRow(1);
    header.font = { bold: true };
    header.fill = { type: "pattern", pattern: "solid", fgColor: { argb: "FFEDE4D3" } };
    const answerCol = table.header.findIndex((cell) => plainOf(cell) === "答え") + 1;
    rows[0].forEach((_, col) => {
      const width = Math.min(60, Math.max(6, ...rows.map((row) => String(row[col] ?? "").length * 1.8)));
      sheet.getColumn(col + 1).width = col + 1 === answerCol ? Math.max(width, 30) : width;
    });
    sheet.eachRow((row, number) => row.eachCell((cell, col) => {
      cell.alignment = { wrapText: true, vertical: "top" };
      // 答えの欄は書いてもらう所なので色を付ける
      if (number > 1 && col === answerCol) cell.fill = { type: "pattern", pattern: "solid", fgColor: { argb: "FFFFF7CC" } };
    }));
    // 表の後の文（「確かめてほしいこと」など）を下に 1 行ずつ
    if (table.notes.length > 0) {
      sheet.addRow([]);
      for (const note of table.notes) {
        const row = sheet.addRow([plainOf(note)]);
        sheet.mergeCells(row.number, 1, row.number, rows[0].length);
        row.getCell(1).alignment = { wrapText: true, vertical: "top" };
        if (/確かめてほしいこと|確認してほしいこと/.test(note)) row.getCell(1).font = { bold: true };
      }
    }
  }
  await workbook.xlsx.writeFile(output);
  return tables;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  const copyTo = [];
  for (let i = args.indexOf("--copy-to"); i >= 0; i = args.indexOf("--copy-to")) {
    if (!args[i + 1]) { console.error("--copy-to にはフォルダを付けてください"); process.exit(1); }
    copyTo.push(args[i + 1]);
    args.splice(i, 2);
  }
  const [input, outputArg] = args;
  if (!input) {
    console.error("使い方: node scripts/md-to-xlsx.mjs <questions.md> [out.xlsx] [--copy-to <folder>]");
    process.exit(1);
  }
  const output = outputArg || input.replace(/\.md$/, ".xlsx");
  const tables = await writeWorkbook(readFileSync(input, "utf8"), output);
  console.log(`${path.basename(output)}: ${tables.length} シート（${tables.map((t) => `${t.heading} ${t.rows.length} 行`).join("・")}）`);
  for (const folder of copyTo) {
    mkdirSync(folder, { recursive: true });
    const target = path.join(folder, path.basename(output));
    copyFileSync(output, target);
    console.log(`コピー: ${target}`);
  }
}
