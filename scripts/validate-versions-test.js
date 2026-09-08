"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { afterEach, test } = require("node:test");

const validator = path.join(__dirname, "validate-versions.js");
const sandboxes = [];

function makeSandbox(version = "0.1.0", manifestVersion = version) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "agent-tasks-version-test-"));
  sandboxes.push(root);
  if (version !== null) {
    fs.writeFileSync(path.join(root, "VERSION"), `${version}\n`);
  }
  fs.writeFileSync(
    path.join(root, "plugin.json"),
    `${JSON.stringify({ name: "agent-tasks", version: manifestVersion }, null, 2)}\n`,
  );
  return root;
}

function run(root, ...args) {
  return spawnSync(process.execPath, [validator, ...args], {
    cwd: root,
    encoding: "utf8",
  });
}

afterEach(() => {
  for (const root of sandboxes.splice(0)) {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test("accepts one valid semantic version across source and manifest", () => {
  const result = run(makeSandbox());

  assert.equal(result.status, 0, result.stdout + result.stderr);
  assert.match(result.stdout, /All plugin manifests use version 0\.1\.0\./);
});

test("rejects a malformed source version", () => {
  const result = run(makeSandbox("release-1"));

  assert.equal(result.status, 1);
  assert.match(result.stderr, /VERSION must contain an unprefixed semantic version/);
});

test("rejects a missing version source", () => {
  const result = run(makeSandbox(null));

  assert.equal(result.status, 1);
  assert.match(result.stderr, /cannot read VERSION/);
});

test("rejects a manifest version that drifts from the source", () => {
  const result = run(makeSandbox("0.1.0", "0.2.0"));

  assert.equal(result.status, 1);
  assert.match(result.stderr, /plugin\.json has version 0\.2\.0; expected 0\.1\.0/);
});
