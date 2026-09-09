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
  "package.json",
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
    let manifest = { name: "agent-tasks", version: manifestVersion };
    if (manifestPath === ".codex-plugin/plugin.json") {
      manifest.skills = "./skills/";
    } else if (manifestPath === ".claude-plugin/plugin.json") {
      manifest.skills = "./skills";
    } else if (manifestPath === ".claude-plugin/marketplace.json") {
      manifest = {
        name: "agent-tasks",
        plugins: [
          {
            name: "agent-tasks",
            version: manifestVersion,
            source: { source: "github", repo: "orenlion1/agent-tasks" },
          },
        ],
      };
    } else if (manifestPath === ".agents/plugins/marketplace.json") {
      manifest = {
        name: "agent-tasks",
        plugins: [
          {
            name: "agent-tasks",
            version: manifestVersion,
            source: { source: "local", path: "./" },
            policy: { installation: "AVAILABLE", authentication: "ON_INSTALL" },
            category: "Productivity",
          },
        ],
      };
    }
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, `${JSON.stringify(manifest, null, 2)}\n`);
  }
  const skillPath = "skills/agent-task/SKILL.md";
  const skill = path.join(root, skillPath);
  const skillVersion = drift[skillPath] ?? version;
  fs.mkdirSync(path.dirname(skill), { recursive: true });
  fs.writeFileSync(
    skill,
    `---\nname: agent-task\nmetadata:\n  version: "${skillVersion}"\n---\n`,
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
  assert.match(result.stdout, /All plugin manifests and installed skill metadata use version 0\.1\.0\./);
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

test("rejects installed skill metadata that drifts from the source", () => {
  const result = run(makeSandbox("0.1.0", { "skills/agent-task/SKILL.md": "0.2.0" }));

  assert.equal(result.status, 1);
  assert.match(result.stderr, /skills\/agent-task\/SKILL\.md has version 0\.2\.0; expected 0\.1\.0/);
});

test("requires a release tag to match the version source", () => {
  const matching = run(makeSandbox(), "--tag", "0.1.0");
  const drifting = run(makeSandbox(), "--tag", "0.2.0");

  assert.equal(matching.status, 0, matching.stdout + matching.stderr);
  assert.equal(drifting.status, 1);
  assert.match(drifting.stderr, /release tag 0\.2\.0 does not match VERSION 0\.1\.0/);
});

test("rejects plugin manifests that do not expose the canonical skill directory", () => {
  for (const manifestPath of [".codex-plugin/plugin.json", ".claude-plugin/plugin.json"]) {
    const root = makeSandbox();
    const file = path.join(root, manifestPath);
    const manifest = JSON.parse(fs.readFileSync(file, "utf8"));
    delete manifest.skills;
    fs.writeFileSync(file, `${JSON.stringify(manifest, null, 2)}\n`);

    const result = run(root);

    assert.equal(result.status, 1, `${manifestPath} was not structurally validated`);
    assert.match(result.stderr, new RegExp(`${manifestPath.replaceAll(".", "\\.")} must expose`));
  }
});

test("rejects a Codex marketplace entry without required policy metadata", () => {
  const root = makeSandbox();
  const manifestPath = ".agents/plugins/marketplace.json";
  const file = path.join(root, manifestPath);
  const manifest = JSON.parse(fs.readFileSync(file, "utf8"));
  delete manifest.plugins[0].policy;
  fs.writeFileSync(file, `${JSON.stringify(manifest, null, 2)}\n`);

  const result = run(root);

  assert.equal(result.status, 1);
  assert.match(result.stderr, /\.agents\/plugins\/marketplace\.json must define plugin policy/);
});

test("repository release metadata uses the 0.2.2 plugin feature version", () => {
  const root = path.resolve(__dirname, "..");

  assert.equal(fs.readFileSync(path.join(root, "VERSION"), "utf8").trim(), "0.2.2");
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
