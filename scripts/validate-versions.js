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

  console.log(`All plugin manifests use version ${expectedVersion}.`);
}

try {
  validate();
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
