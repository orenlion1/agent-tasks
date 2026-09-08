"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { afterEach, test } = require("node:test");

const validator = path.join(__dirname, "validate-versions.js");
const sandboxes = [];
const manifestPaths = [
  "plugin.json",
  ".codex-plugin/plugin.json",
  ".claude-plugin/plugin.json",
  ".claude-plugin/marketplace.json",
  ".agents/plugins/marketplace.json",
];

function makeSandbox(version = "0.1.0", drift = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "agent-tasks-version-test-"));
  sandboxes.push(root);
  if (version !== null) {
    fs.writeFileSync(path.join(root, "VERSION"), `${version}\n`);
  }
  for (const manifestPath of manifestPaths) {
    const file = path.join(root, manifestPath);
    const manifestVersion = drift[manifestPath] ?? version;
    const manifest = manifestPath.endsWith("marketplace.json")
      ? { name: "agent-tasks", plugins: [{ name: "agent-tasks", version: manifestVersion }] }
      : { name: "agent-tasks", version: manifestVersion };
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, `${JSON.stringify(manifest, null, 2)}\n`);
  }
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
  const result = run(makeSandbox("0.1.0", { "plugin.json": "0.2.0" }));

  assert.equal(result.status, 1);
  assert.match(result.stderr, /plugin\.json has version 0\.2\.0; expected 0\.1\.0/);
});

test("validates every plugin and marketplace manifest", () => {
  for (const manifestPath of manifestPaths.slice(1)) {
    const result = run(makeSandbox("0.1.0", { [manifestPath]: "0.2.0" }));

    assert.equal(result.status, 1, `${manifestPath} was not validated`);
    assert.match(result.stderr, new RegExp(`${manifestPath.replaceAll(".", "\\.")} has version`));
  }
});

test("repository host manifests expose only the agent-task skill package", () => {
  const root = path.resolve(__dirname, "..");
  const codex = JSON.parse(fs.readFileSync(path.join(root, ".codex-plugin/plugin.json"), "utf8"));
  const claude = JSON.parse(fs.readFileSync(path.join(root, ".claude-plugin/plugin.json"), "utf8"));
  const claudeMarketplace = JSON.parse(
    fs.readFileSync(path.join(root, ".claude-plugin/marketplace.json"), "utf8"),
  );
  const agentMarketplace = JSON.parse(
    fs.readFileSync(path.join(root, ".agents/plugins/marketplace.json"), "utf8"),
  );

  assert.equal(codex.skills, "./skills/");
  assert.equal(claude.skills, "./skills");
  assert.deepEqual(claudeMarketplace.plugins.map(({ name }) => name), ["agent-tasks"]);
  assert.deepEqual(agentMarketplace.plugins.map(({ name }) => name), ["agent-tasks"]);
});
