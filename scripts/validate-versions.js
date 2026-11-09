#!/usr/bin/env node

"use strict";

const { readFileSync } = require("node:fs");
const path = require("node:path");

const manifestPaths = [
  "plugin.json",
  "package.json",
  ".codex-plugin/plugin.json",
  ".claude-plugin/plugin.json",
  ".claude-plugin/marketplace.json",
  ".agents/plugins/marketplace.json",
  "plugin/.codex-plugin/plugin.json",
  "plugin/.claude-plugin/plugin.json",
];
const stableSemver = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
const skillPaths = [
  "skills/external-docs/SKILL.md", "plugin/skills/external-docs/SKILL.md",
  "skills/agent-task/SKILL.md", "plugin/skills/agent-task/SKILL.md",
  "skills/workflow-artifact-naming/SKILL.md", "plugin/skills/workflow-artifact-naming/SKILL.md",
  "skills/open-edit-close-execute/SKILL.md", "plugin/skills/open-edit-close-execute/SKILL.md",
];

function readText(filePath) {
  try {
    return readFileSync(filePath, "utf8").trim();
  } catch (error) {
    throw new Error(`cannot read ${filePath}: ${error.message}`);
  }
}

function readManifestVersion(manifestPath) {
  const manifest = readManifest(manifestPath);
  return manifest.version ?? manifest.plugins?.[0]?.version;
}

function readManifest(manifestPath) {
  try {
    return JSON.parse(readText(manifestPath));
  } catch (error) {
    throw new Error(`cannot read ${manifestPath}: ${error.message}`);
  }
}

function validateHostContracts() {
  const hostSkillPaths = new Map([
    [".codex-plugin/plugin.json", "./skills/"],
    [".claude-plugin/plugin.json", "./skills"],
  ]);
  for (const [manifestPath, expectedSkills] of hostSkillPaths) {
    const manifest = readManifest(manifestPath);
    if (manifest.skills !== expectedSkills) {
      throw new Error(
        `${manifestPath} must expose the canonical skill directory as ${expectedSkills}`,
      );
    }
  }

  const marketplacePath = ".agents/plugins/marketplace.json";
  const plugin = readManifest(marketplacePath).plugins?.[0];
  if (
    plugin?.policy?.installation !== "AVAILABLE" ||
    plugin?.policy?.authentication !== "ON_INSTALL" ||
    plugin?.category !== "Productivity"
  ) {
    throw new Error(`${marketplacePath} must define plugin policy and category metadata`);
  }

  const claudeSource = readManifest(
    ".claude-plugin/marketplace.json",
  ).plugins?.[0]?.source;
  if (
    plugin?.source?.source !== "local" ||
    plugin?.source?.path !== "./plugin" ||
    claudeSource !== "./plugin"
  ) {
    throw new Error("marketplace sources must resolve ./plugin");
  }
}

function readSkillVersion(skillPath) {
  const text = readText(skillPath);
  const frontmatter = text.match(/^---\n([\s\S]*?)\n---(?:\n|$)/);
  const expectedName = path.basename(path.dirname(skillPath));
  const name = frontmatter?.[1].match(/^name:\s*["']?([^"'#\s]+)["']?\s*$/m)?.[1];
  if (name !== expectedName) {
    throw new Error(`${skillPath} must have name ${expectedName}; found ${name ?? "<missing>"}`);
  }
  const metadata = frontmatter?.[1].match(/^metadata:\s*\n((?:^[ \t]+.*(?:\n|$))*)/m);
  return metadata?.[1].match(/^[ \t]+version:\s*["']?([^"'#\s]+)["']?\s*$/m)?.[1];
}

function validate() {
  const expectedVersion = readText("VERSION");
  if (!stableSemver.test(expectedVersion)) {
    throw new Error(
      `VERSION must contain an unprefixed semantic version; found ${expectedVersion || "<empty>"}`,
    );
  }

  for (const manifestPath of manifestPaths) {
    const version = readManifestVersion(manifestPath);
    if (version !== expectedVersion) {
      throw new Error(
        `${manifestPath} has version ${version ?? "<missing>"}; expected ${expectedVersion}`,
      );
    }
  }

  for (const skillPath of skillPaths) {
    const skillVersion = readSkillVersion(skillPath);
    if (skillVersion !== expectedVersion) {
      throw new Error(
        `${skillPath} has version ${skillVersion ?? "<missing>"}; expected ${expectedVersion}`,
      );
    }
  }

  validateHostContracts();

  const args = process.argv.slice(2);
  if (args.length !== 0 && (args.length !== 2 || args[0] !== "--tag")) {
    throw new Error("usage: node scripts/validate-versions.js [--tag <version>]");
  }
  if (args[0] === "--tag" && args[1] !== expectedVersion) {
    throw new Error(`release tag ${args[1]} does not match VERSION ${expectedVersion}`);
  }

  console.log(`All plugin manifests and installed skill metadata use version ${expectedVersion}.`);
}

try {
  validate();
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
