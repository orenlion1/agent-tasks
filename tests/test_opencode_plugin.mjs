import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

test("package exposes the 0.2.21 OpenCode plugin entrypoint", () => {
  const manifest = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));

  assert.equal(manifest.name, "agent-tasks");
  assert.equal(manifest.version, "0.2.21");
  assert.equal(manifest.exports, "./opencode-plugin.mjs");
  assert.equal(manifest.dependencies, undefined);
});

test("V2 adapter registers the canonical agent-task skill", async () => {
  const moduleUrl = pathToFileURL(path.join(root, "opencode-plugin.mjs"));
  const { default: plugin } = await import(moduleUrl.href);
  let registered;

  assert.equal(plugin.id, "agent-tasks");
  await plugin.setup({
    skill: {
      async transform(callback) {
        callback({
          add(skill) {
            registered = skill;
          },
        });
      },
    },
  });

  assert.equal(registered.id, "agent-task");
  assert.equal(registered.name, "agent-task");
  assert.match(registered.description, /agent-tasks workflow/);
  assert.equal(
    registered.location,
    path.join(root, "skills", "agent-task", "SKILL.md"),
  );
  assert.match(registered.content, /^# Agent Task/m);
  assert.doesNotMatch(registered.content, /^---$/m);
});
