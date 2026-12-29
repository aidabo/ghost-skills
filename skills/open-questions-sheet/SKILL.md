---
name: open-questions-sheet
description: Keep a project's open questions and spec confirmations (確認したいこと・仕様の確認) as a Markdown list in docs with an Excel copy for the user to answer, and copy answers back. Use when development raises questions for the user or a client, when asked to put questions in docs, to make the Q&A list into Excel, or to import answers written in the Excel.
---

# Open questions sheet（確認したいことの一覧: Markdown ＋ Excel）

Questions that block or shape development go into **one Markdown file in the project's docs** (the source of truth), with an **Excel copy** the user can read, share and fill in. Answers come back from the Excel into the Markdown.

## The Markdown file

Create it once per project area, e.g. `docs/planning/<area>-open-questions.md`, and link it from the docs index. Use this shape (column names matter: the scripts find `No.` and `答え`):

```markdown
# <分野>: 確認したいこと（仕様の確認の一覧）

<作成日・使い方: 答えは「答え」の欄か会話で。決まったら「決まったこと」へ移し、計画書・作業表にも写す>

## 待っているもの

| No. | 日付 | 分野 | 確認したいこと | 選択肢・私の案 | 答え | 状態 |
|---|---|---|---|---|---|---|
| Q-1 | YYYY-MM-DD | … | 具体的に（ファイル名・行・件数・金額・章） | A: … ／ B: …（おすすめを先に） | | 待ち |

### Q-1 の詳細（必要なときだけ。行・章ごとの表）

## 決まったこと

| No. | 日付 | 分野 | 決まったこと |
|---|---|---|---|
```

Rules:
- **Be concrete.** Name the file, sheet, row numbers, dates, amounts, chapters and who must act. Put row/chapter detail in a `### Q-n の…` sub-table. Vague questions get sent back.
- **No personal data**: no names, addresses, phone numbers, free-text memo fields that may contain names. Use file names, row numbers, dates, amounts and counts.
- Number questions `Q-1, Q-2, …` and never reuse a number. When answered: set 状態 to 決定, add a row to 決まったこと (`D-a, D-b, …`), and copy the decision into the plan/task docs it affects. A partial answer stays in 待っているもの with the remainder split into a new Q.
- In conversation, refer to questions by number (「Q-1 の答えを待っています」).

## Excel copy

The skill bundles its own dependency (exceljs). Install once: `npm install --prefix <skill-directory>`.

1. Make the Excel next to the Markdown (one sheet per `##`/`###` heading that has a table; header bold and frozen; the 答え column highlighted for writing):
   `node <skill-directory>/scripts/md-to-xlsx.mjs docs/planning/<area>-open-questions.md --copy-to <folder the user opens>`
   - Without an output path it writes `<same name>.xlsx` beside the Markdown. Commit both.
   - `--copy-to` (repeatable) also copies it where the user works (e.g. a Windows folder such as `/mnt/c/temp/<project>`). Ask the user once where that is and remember it.
2. Re-run after every change to the Markdown so the Excel never drifts. Tell the user the Excel paths.

## Answers written in the Excel

`node <skill-directory>/scripts/answers-from-xlsx.mjs <questions.md> <answers.xlsx>` shows which 答え cells differ, matched by `No.`; add `--write` to write them into the Markdown. Only the 答え column is copied (question text is edited in Markdown). Then update 状態 and 決まったこと by hand, regenerate the Excel, and act on the answers.

## Validation

- `npm test --prefix <skill-directory>` (table parsing, round trip Markdown → Excel → answers → Markdown, `|` escaping).
- After generating, open the Excel (or read it back) and check the sheet names and row counts the script prints match the Markdown.
