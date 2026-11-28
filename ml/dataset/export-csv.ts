/**
 * Exports questions.json and candidates.json to CSV files for easy reading in Excel / Google Sheets.
 * The CSV files are a read-only view: edit the JSON files, then export again.
 *
 * Run with: npm run dataset:csv -- [--domain dsa]
 */
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const domainIndex = args.indexOf("--domain");
const DOMAIN = domainIndex !== -1 ? args[domainIndex + 1] : "dsa";
const folder = path.join(process.cwd(), "ml", "dataset", DOMAIN);

type Row = Record<string, unknown> & { review?: Record<string, unknown> };

const COLUMNS: [string, (row: Row) => unknown][] = [
  ["id", (r) => r.id],
  ["topic", (r) => r.topic],
  ["difficulty", (r) => r.difficulty],
  ["type", (r) => r.type],
  ["review_status", (r) => r.review?.status ?? "in bank"],
  ["original_title", (r) => r.review?.original_title ?? ""],
  ["question", (r) => r.question],
  ["original_question", (r) => r.review?.original_question ?? ""],
  ["reference_answer", (r) => r.reference_answer],
  ["key_points", (r) => (r.key_points as string[] | undefined)?.map((p, i) => `${i + 1}. ${p}`).join("\n")],
  ["time_complexity", (r) => r.time_complexity],
  ["space_complexity", (r) => r.space_complexity],
  ["follow_ups", (r) => (r.follow_ups as string[] | undefined)?.map((p, i) => `${i + 1}. ${p}`).join("\n")],
  ["function_signature", (r) => r.function_signature ?? ""],
  ["test_case_count", (r) => (r.test_cases as unknown[] | undefined)?.length ?? 0],
  ["test_cases", (r) => (r.test_cases ? JSON.stringify(r.test_cases) : "")],
  ["solution_code", (r) => r.review?.solution_code ?? ""],
  ["source", (r) => r.source ?? ""],
];

function cell(value: unknown): string {
  const text = value === undefined || value === null ? "" : String(value);
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

for (const name of ["questions", "candidates"]) {
  const jsonFile = path.join(folder, `${name}.json`);
  if (!existsSync(jsonFile)) continue;
  const rows = JSON.parse(readFileSync(jsonFile, "utf8")) as Row[];
  const lines = [
    COLUMNS.map(([header]) => header).join(","),
    ...rows.map((row) => COLUMNS.map(([, get]) => cell(get(row))).join(",")),
  ];
  const csvFile = path.join(folder, `${name}.csv`);
  // The BOM makes Excel read the file as UTF-8.
  writeFileSync(csvFile, `﻿${lines.join("\r\n")}\r\n`);
  console.log(`Wrote ${rows.length} rows to ${path.relative(process.cwd(), csvFile)}`);
}
