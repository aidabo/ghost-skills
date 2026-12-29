import { strict as assert } from "node:assert";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { test } from "node:test";
import ExcelJS from "exceljs";
import { answersOf, applyAnswers } from "../scripts/answers-from-xlsx.mjs";
import { tablesOf } from "../scripts/lib.mjs";
import { writeWorkbook } from "../scripts/md-to-xlsx.mjs";

const MD = `# 確認したいこと

## 待っているもの

| No. | 分野 | 確認したいこと | 答え | 状態 |
|---|---|---|---|---|
| Q-1 | 会計 | **3 月**の扱い \\| A か B | | 待ち |
| Q-2 | 名簿 | \`a.xlsx\` のパスワード | 前の答え | 待ち |

### Q-1 の行

| 行 | 金額 |
|---|---|
| 14 | 100 円 |

確かめてほしいこと: ① 14 行目の勘定課目

## 決まったこと

| No. | 決まったこと |
|---|---|
| D-a | 第 59 回と同じ |
`;

test("見出しごとの表を読む（区切りの行は除く・エスケープした | は区切らない）", () => {
  const tables = tablesOf(MD);
  assert.deepEqual(tables.map((t) => [t.heading, t.rows.length]), [["待っているもの", 2], ["Q-1 の行", 1], ["決まったこと", 1]]);
  assert.equal(tables[0].rows[0].cells.length, 5);
});

test("Excel にして、答えを書いて、Markdown に戻す（答えの欄だけ・No. で合わせる）", async () => {
  const dir = mkdtempSync(path.join(tmpdir(), "oqs-"));
  const file = path.join(dir, "q.xlsx");
  await writeWorkbook(MD, file);

  const workbook = new ExcelJS.Workbook();
  await workbook.xlsx.readFile(file);
  assert.deepEqual(workbook.worksheets.map((s) => s.name), ["待っているもの", "Q-1 の行", "決まったこと"]);
  const sheet = workbook.getWorksheet("待っているもの");
  assert.equal(sheet.getRow(2).getCell(3).value, "3 月の扱い | A か B"); // 太字・エスケープは外れる
  const detail = workbook.getWorksheet("Q-1 の行");
  assert.equal(detail.getRow(4).getCell(1).value, "確かめてほしいこと: ① 14 行目の勘定課目"); // 表の後の文も載る
  sheet.getRow(2).getCell(4).value = "A（前の年度）\n会計に確認済み";
  sheet.getRow(2).getCell(3).value = "Excel で書き換えた質問"; // 質問の欄は戻さない
  await workbook.xlsx.writeFile(file);

  const answers = await answersOf(file);
  assert.equal(answers.get("Q-1"), "A（前の年度）\n会計に確認済み");
  assert.equal(answers.get("Q-2"), "前の答え");

  const { markdown, changes } = applyAnswers(MD, answers);
  assert.deepEqual(changes.map((c) => c.no), ["Q-1"]); // Q-2 は同じなので変えない
  assert.match(markdown, /\| Q-1 \| 会計 \| \*\*3 月\*\*の扱い \\\| A か B \| A（前の年度）<br>会計に確認済み \| 待ち \|/);
  assert.doesNotMatch(markdown, /Excel で書き換えた質問/);
  assert.match(markdown, /\| 14 \| 100 円 \|/);
});

test("答えの | はエスケープする（表を壊さない）", () => {
  const { markdown } = applyAnswers(MD, new Map([["Q-1", "A | B"]]));
  assert.match(markdown, /\| A \\\| B \| 待ち \|/);
});

test("重なったシート名も 31 字以内・使えない文字なし", async () => {
  const { sheetNameOf } = await import("../scripts/lib.mjs");
  const used = new Set();
  for (let i = 0; i < 12; i++) {
    const name = sheetNameOf("あ/い:う*[え]".repeat(6), used);
    assert.ok(name.length <= 31, name);
    assert.doesNotMatch(name, /[\\/?*[\]:]/);
  }
  assert.equal(used.size, 12);
});
