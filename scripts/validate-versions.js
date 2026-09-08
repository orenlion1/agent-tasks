#!/usr/bin/env node

"use strict";

const { readFileSync } = require("node:fs");

const manifestPaths = [
  "plugin.json",
  ".codex-plugin/plugin.json",
  ".claude-plugin/plugin.json",
  ".claude-plugin/marketplace.json",
  ".agents/plugins/marketplace.json",
];
const stableSemver = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
const skillPath = "skills/agent-task/SKILL.md";

function readText(filePath) {
  try {
    return readFileSync(filePath, "utf8").trim();
  } catch (error) {
    throw new Error(`cannot read ${filePath}: ${error.message}`);
  }
}

function readManifestVersion(manifestPath) {
  let manifest;
  try {
    manifest = JSON.parse(readText(manifestPath));
  } catch (error) {
    throw new Error(`cannot read ${manifestPath}: ${error.message}`);
  }
  return manifest.version ?? manifest.plugins?.[0]?.version;
}

function readSkillVersion() {
  const text = readText(skillPath);
  const frontmatter = text.match(/^---\n([\s\S]*?)\n---(?:\n|$)/);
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

  const skillVersion = readSkillVersion();
  if (skillVersion !== expectedVersion) {
    throw new Error(
      `${skillPath} has version ${skillVersion ?? "<missing>"}; expected ${expectedVersion}`,
    );
  }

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
