// The website and the API keep their own copies of a few rules. These tests make sure they agree.

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { FIELDS, isOpenField, OPEN_FIELDS } from "../lib/fields.ts";
import { formatClock, formatDuration, ordinal } from "../lib/format.ts";
import { formatPoints, pointsByPlace } from "../lib/points.ts";
import { isAnswered, nextQuestion, splitMaths } from "../lib/questions.ts";

const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = (...parts) => readFileSync(path.join(WEB, ...parts), "utf8");

test("points match the table the API uses", () => {
  const table = JSON.parse(read("..", "shared", "points-table.json"));
  for (const [players, points] of Object.entries(table)) {
    assert.deepEqual(pointsByPlace(Number(players)), points);
  }
});

test("fields match the API, and only mathematics is open", () => {
  const api = read("..", "api", "app", "fields.py");
  const names = Object.fromEntries([...api.matchAll(/^ {4}"(\w+)": "([^"]+)",$/gm)].map((match) => [match[1], match[2]]));
  assert.deepEqual(Object.fromEntries(FIELDS.map((field) => [field.key, field.name])), names);

  const open = JSON.parse(api.match(/^OPEN_FIELDS = (\[.*\])$/m)[1]);
  assert.deepEqual(OPEN_FIELDS.map((field) => field.key), open);
  assert.deepEqual(open, ["math"]);
  assert.equal(isOpenField("software"), false);
  assert.equal(isOpenField(""), false);
});

test("numbers read well", () => {
  assert.deepEqual([1, 2, 3, 4, 11, 12, 13, 21, 112].map(ordinal), [
    "1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "112th",
  ]);
  assert.equal(formatClock(65), "1:05");
  assert.equal(formatDuration(90), "1 min 30 sec");
  assert.deepEqual([25, 0, -15].map(formatPoints), ["+25", "0", "−15"]);
});

test("the website doesn't promise paid work we don't have", () => {
  const promises = /\bpaid\b|better pay|earn money|AI Lab/i;
  for (const folder of ["app", "components", "lib", "public"]) {
    for (const file of readdirSync(path.join(WEB, folder), { recursive: true })) {
      if (/\.(tsx?|webmanifest)$/.test(file)) {
        assert.doesNotMatch(read(folder, file), promises, `${folder}/${file}`);
      }
    }
  }
});

test("the website is in English only", () => {
  // Letters from other alphabets. Names people type are data, so they never appear in these files.
  const otherLetters = /(?=\p{L})[^\p{Script=Latin}\p{Script=Common}\p{Script=Greek}]/u;
  for (const folder of ["app", "components", "lib", "public"]) {
    for (const file of readdirSync(path.join(WEB, folder), { recursive: true })) {
      if (/\.(tsx?|css|webmanifest)$/.test(file)) {
        assert.doesNotMatch(read(folder, file), otherLetters, `${folder}/${file}`);
        assert.doesNotMatch(read(folder, file), /(any|your own|the same|the) language/i, `${folder}/${file}`);
      }
    }
  }
});

test("maths between dollar signs is found, and a lone dollar sign stays text", () => {
  assert.deepEqual(splitMaths("What is $2^3$?"), [
    { maths: false, text: "What is " },
    { maths: true, text: "2^3" },
    { maths: false, text: "?" },
  ]);
  assert.deepEqual(splitMaths("It costs $5."), [{ maths: false, text: "It costs $5." }]);
});

test("skipped questions come back at the end", () => {
  const open = { your_answer: null, your_typed: null };
  const questions = [{ id: "a", ...open }, { id: "b", your_answer: null, your_typed: "0" }, { id: "c", ...open }];
  assert.equal(isAnswered(questions[1]), true);
  assert.equal(nextQuestion(questions, []).id, "a");
  assert.equal(nextQuestion(questions, ["a"]).id, "c");
  assert.equal(nextQuestion(questions, ["a", "c"]).id, "a");
  assert.equal(nextQuestion(questions, ["c", "a"]).id, "c");
  assert.equal(nextQuestion([questions[1]], ["a"]), null);
});
