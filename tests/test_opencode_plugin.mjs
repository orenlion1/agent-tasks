import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

test("package exposes the 0.2.49 OpenCode plugin entrypoint", () => {
  const manifest = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));

  assert.equal(manifest.name, "agent-tasks");
  assert.equal(manifest.version, "0.2.49");
  assert.equal(manifest.exports, "./opencode-plugin.mjs");
  assert.equal(manifest.dependencies, undefined);
});

test("V2 adapter registers every canonical skill using the current Skill.Info path", async () => {
  const moduleUrl = pathToFileURL(path.join(root, "opencode-plugin.mjs"));
  const { default: plugin } = await import(moduleUrl.href);
  const registered = [];

  assert.equal(plugin.id, "agent-tasks");
  await plugin.setup({
    skill: {
      async transform(callback) {
        callback({
          add(skill) {
            registered.push(skill);
          },
        });
      },
    },
  });

  assert.deepEqual(registered.map(({ id }) => id), [
    "agent-task", "workflow-artifact-naming", "open-edit-close-execute", "doc-storage", "config-manager",
  ]);
  for (const skill of registered) {
    assert.equal(skill.name, skill.id);
    assert.equal(skill.path, path.join(root, "skills", skill.id, "SKILL.md"));
    assert.equal(skill.location, undefined);
    assert.match(skill.content, /^# /m);
    assert.doesNotMatch(skill.content, /^---$/m);
  }
  assert.match(registered[3].description, /Configure document storage/);
  const source = fs.readFileSync(registered[4].path, "utf8");
  const description = source.match(/^description: (".*")$/m)[1];
  assert.equal(registered[4].description, description);
  assert.match(description, /\.env profiles/);
  assert.match(description, /\.settings/);
  assert.match(registered[0].description, /agent-tasks workflow/);
  assert.match(registered[1].description, /TASK, SPEC, PLAN, REPORT, LOG/);
  assert.match(registered[2].description, /open task/);
  assert.match(registered[2].description, /edit TASK\.md/);
});
