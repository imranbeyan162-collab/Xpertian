// Runs every check and prints one line for each. Use it before every commit: npm test
// Checks run side by side, a few at a time, so it's quick without freezing the computer.

import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { freemem } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const API = path.join(ROOT, "api");
const WEB = path.join(ROOT, "web");
// Fewer at a time when the computer is short of memory
const AT_ONCE = freemem() < 2.5 * 1024 ** 3 ? 2 : 3;

const pythons = ["venv/Scripts/python.exe", "venv/bin/python", ".venv/Scripts/python.exe", ".venv/bin/python"];
const python = pythons.map((file) => path.join(API, file)).find(existsSync);
if (!python) {
  console.error("No Python environment found in api/. See README.md for the setup steps.");
  process.exit(1);
}
const next = path.join(WEB, "node_modules/next/dist/bin/next");
const tsc = path.join(WEB, "node_modules/typescript/bin/tsc");
const eslint = path.join(WEB, "node_modules/eslint/bin/eslint.js");
const npm = process.env.npm_execpath ?? path.join(path.dirname(process.execPath), "node_modules/npm/bin/npm-cli.js");

// Things that look like real keys or a database address with a password in it
const SECRETS = "gsk_[A-Za-z0-9]{20}|sk-[A-Za-z0-9_-]{20}|gh[pous]_[A-Za-z0-9]{30}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY|postgres(ql)?://[^:/ ]+:[^@ ]+@";

// These two test files need no database, so they run on their own
const QUESTION_TESTS = ["tests/test_recipes.py", "tests/test_formula.py"];

// The slowest ones go first, so the others can finish around them
const CHECKS = [
  { name: "API tests: playing", run: [python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_playing.py"], cwd: API },
  { name: "API tests: every kind of question", run: [python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--noconftest", ...QUESTION_TESTS], cwd: API },
  // Runs beside the playing tests, with its own throwaway database
  {
    name: "API tests: the rest",
    run: [python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--ignore=tests/test_playing.py", ...QUESTION_TESTS.map((file) => `--ignore=${file}`)],
    cwd: API,
  },
  { name: "Website builds", run: [process.execPath, next, "build"], cwd: WEB },
  { name: "Website types", run: [process.execPath, tsc, "--noEmit", "-p", "."], cwd: WEB, after: "Website builds" },
  { name: "Website code rules", run: [process.execPath, eslint, "."], cwd: WEB, after: "Website types" },
  { name: "Website tests", run: [process.execPath, "--test", "tests/*.test.mjs"], cwd: WEB },
  { name: "Website packages are safe", run: [process.execPath, npm, "audit"], cwd: WEB },
  { name: "API packages are safe", run: [python, "-m", "pip_audit", "--progress-spinner", "off"], cwd: API },
  // git grep answers 1 when it finds nothing, which is what we want
  { name: "No secrets in the code", run: ["git", "grep", "-nIE", SECRETS], cwd: ROOT, passWhen: 1 },
  { name: "No secret files saved in git", run: ["git", "ls-files", "--error-unmatch", "api/.env"], cwd: ROOT, passWhen: 1 },
];

function runCheck(check) {
  const started = Date.now();
  return new Promise((resolve) => {
    const [command, ...args] = check.run;
    const child = spawn(command, args, {
      cwd: check.cwd,
      env: { ...process.env, PYTHONUTF8: "1", NEXT_TELEMETRY_DISABLED: "1" },
    });
    let output = "";
    child.stdout.on("data", (text) => (output += text));
    child.stderr.on("data", (text) => (output += text));
    child.on("error", (error) => resolve({ passed: false, output: String(error), started }));
    child.on("close", (code) => resolve({ passed: code === (check.passWhen ?? 0), output, started }));
  }).then((result) => {
    const seconds = ((Date.now() - result.started) / 1000).toFixed(0);
    console.log(`${result.passed ? "PASS" : "FAIL"}  ${check.name} (${seconds}s)`);
    return { ...check, ...result };
  });
}

const waiting = [...CHECKS];
const done = new Map();

async function worker() {
  while (waiting.length > 0) {
    // The big website checks wait for each other: two write the same files, and together they need too much memory
    const index = waiting.findIndex((check) => !check.after || done.has(check.after));
    if (index === -1) {
      await new Promise((resolve) => setTimeout(resolve, 200));
      continue;
    }
    const [check] = waiting.splice(index, 1);
    done.set(check.name, await runCheck(check));
  }
}

await Promise.all(Array.from({ length: AT_ONCE }, worker));

const failed = [...done.values()].filter((check) => !check.passed);
for (const check of failed) {
  console.log(`\n--- ${check.name} ---\n${check.output.trim().split("\n").slice(-40).join("\n")}`);
}
console.log(failed.length === 0 ? `\nAll ${done.size} checks passed.` : `\n${failed.length} of ${done.size} checks failed.`);
process.exit(failed.length === 0 ? 0 : 1);
