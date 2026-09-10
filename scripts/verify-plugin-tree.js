#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");

function listFiles(directory, prefix = "") {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const relative = path.posix.join(prefix, entry.name);
    return entry.isDirectory()
      ? listFiles(path.join(directory, entry.name), relative)
      : [relative];
  });
}

function compare(expectedRoot, actualRoot) {
  const expected = new Set(listFiles(expectedRoot));
  const actual = new Set(listFiles(actualRoot));
  const missing = [...expected].filter((file) => !actual.has(file)).sort();
  const unexpected = [...actual].filter((file) => !expected.has(file)).sort();
  const shared = [...expected].filter((file) => actual.has(file));
  const notRegular = shared.filter(
    (file) => !fs.lstatSync(path.join(actualRoot, file)).isFile(),
  );
  const changed = shared.filter(
    (file) =>
      !notRegular.includes(file) &&
      !fs
        .readFileSync(path.join(expectedRoot, file))
        .equals(fs.readFileSync(path.join(actualRoot, file))),
  );
  const modeChanged = shared.filter((file) => {
    if (notRegular.includes(file)) return false;
    const expectedMode = fs.statSync(path.join(expectedRoot, file)).mode & 0o111;
    const actualMode = fs.statSync(path.join(actualRoot, file)).mode & 0o111;
    return expectedMode !== actualMode;
  });
  return { missing, unexpected, changed, modeChanged, notRegular };
}

const args = process.argv.slice(2);
if (args.length !== 2) {
  console.error("usage: node scripts/verify-plugin-tree.js <expected> <actual>");
  process.exit(2);
}

const [expectedRoot, actualRoot] = args.map((value) => path.resolve(value));
const differences = compare(expectedRoot, actualRoot);
if (Object.values(differences).some((entries) => entries.length > 0)) {
  for (const [kind, entries] of Object.entries(differences)) {
    if (entries.length > 0) console.error(`${kind}: ${entries.join(", ")}`);
  }
  process.exit(1);
}

console.log(`Installed plugin matches ${listFiles(expectedRoot).length} allowed files.`);
