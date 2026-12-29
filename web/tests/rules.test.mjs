// The website and the API keep their own copies of a few rules. These tests make sure they agree.

import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { FIELDS, isOpenField, OPEN_FIELDS, TOPICS } from "../lib/fields.ts";
import { describeChallenge, describeOpponents, formatClock, formatDuration, ordinal, secondsEach } from "../lib/format.ts";
import { describeLeftToday, describeLevel, describeProgress, formatPoints, MAX_APART, pointsByPlace, POINTS_PER_LEVEL } from "../lib/points.ts";
import { isAnswered, splitMaths } from "../lib/questions.ts";

const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const read = (...parts) => readFileSync(path.join(WEB, ...parts), "utf8");

test("points match the table the API uses", () => {
  const table = JSON.parse(read("..", "shared", "points-table.json"));
  assert.deepEqual(Object.keys(table), ["0", "1000", "2000"]);
  for (const [yours, rows] of Object.entries(table)) {
    for (const [players, points] of Object.entries(rows)) {
      assert.deepEqual(pointsByPlace(Number(players), Number(yours)), points, `${players} players at ${yours}`);
    }
  }
  assert.deepEqual([999, 1999].map((yours) => pointsByPlace(2, yours)), [[100, 0], [50, -25]]);
});

test("levels and the points gap match the API", () => {
  assert.equal(POINTS_PER_LEVEL, Number(read("..", "api", "app", "bank.py").match(/^POINTS_PER_LEVEL = (\d+)$/m)[1]));
  assert.equal(MAX_APART, Number(read("..", "api", "app", "points.py").match(/^MOST_APART = (\d+)$/m)[1]));
});

test("topics match the API", () => {
  const topics = [...read("..", "api", "app", "fields.py").matchAll(/^ {4}"(\w+)": Topic\("([^"]+)"/gm)];
  assert.deepEqual(TOPICS.map((topic) => [topic.key, topic.name]), topics.map((match) => [match[1], match[2]]));
  assert.equal(topics.length, 2);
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
  assert.equal(describeOpponents(41, 60), "beat 41 of 60 opponents");
  assert.equal(describeOpponents(1, 1), "beat 1 of 1 opponent");
  assert.equal(describeOpponents(0, 3), "played 3 opponents");
  const maths = { key: "math", name: "Mixed maths", points: 400, level: 1, played: 0, won: 0, start_from: "Geometry", left_today: null };
  assert.equal(describeProgress(maths), "You'll start at 400, because of your Geometry points");
  assert.equal(describeLevel(maths), "You'll start Mixed maths at level 1 with 400 points, because of your Geometry points.");
  assert.equal(describeProgress({ ...maths, start_from: "", points: 1620, level: 4 }), "380 more points to level 5");
  assert.equal(describeLevel({ ...maths, start_from: "", points: 1620, level: 4 }), "You're at level 4 in Mixed maths, with 1,620 points.");
  assert.match(describeProgress({ ...maths, start_from: "", points: 5200, level: 10 }), /keep counting/);
  assert.match(describeLeftToday(3), /^You have 3 challenges for points left today/);
  assert.match(describeLeftToday(1), /^You have 1 challenge for points/);
  assert.match(describeLeftToday(0), /just for fun/);
  assert.equal(formatClock(65), "1:05");
  assert.equal(formatDuration(90), "1 min 30 sec");
  assert.equal(describeChallenge(10, secondsEach(312, 10)), "10 questions, about 30 seconds each");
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

test("a question you passed on isn't answered", () => {
  assert.equal(isAnswered({ your_answer: null, your_typed: null }), false);
  assert.equal(isAnswered({ your_answer: null, your_typed: "0" }), true);
  assert.equal(isAnswered({ your_answer: 0, your_typed: null }), true);
});

test("nobody can pick a level, a difficulty, a time or a photo", () => {
  const form = read("components", "challenge-form.tsx") + read("components", "dashboard.tsx");
  assert.doesNotMatch(form, /legend="(Level|Difficulty|Time)"|duration_seconds:|from-photos|mode=photo|type="file"/);
});

test("the website can draw everything the API sends, and says that it isn't exact", () => {
  const figure = read("components", "figure.tsx");
  const kinds = read("..", "api", "app", "recipes", "drawing.py").match(/^KINDS = \(([^)]+)\)$/m)[1];
  assert.deepEqual([...figure.matchAll(/case "(\w+)":/g)].map(([, kind]) => kind).sort(), [...kinds.matchAll(/"(\w+)"/g)].map(([, kind]) => kind).sort());
  assert.match(figure, /Not drawn exactly/);
  // Labels are text, never code
  assert.doesNotMatch(figure, /dangerouslySetInnerHTML/);
  for (const page of ["game.tsx", "results.tsx"]) assert.match(read("components", page), /<Figure /, page);
});
