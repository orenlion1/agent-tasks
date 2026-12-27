#!/usr/bin/env node
/** Verify the actual npm-installed adapter's complete OpenCode registration. */
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const expectedIds = ["agent-task", "workflow-artifact-naming", "open-edit-close-execute", "doc-storage", "config-manager"];
const checkout = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

async function verify(packageDirectory) {
  assert.equal(typeof packageDirectory, "string", "provide the installed package directory");
  assert.ok(path.isAbsolute(packageDirectory), "installed package directory must be absolute");
  const root = fs.realpathSync(packageDirectory);
  const manifest = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
  const sourceManifest = JSON.parse(fs.readFileSync(path.join(checkout, "package.json"), "utf8"));
  assert.equal(manifest.name, "agent-tasks", "wrong installed package");
  assert.equal(manifest.version, sourceManifest.version, "installed version differs from the tag checkout");
  assert.equal(manifest.exports, "./opencode-plugin.mjs", "wrong installed adapter export");
  const { default: plugin } = await import(pathToFileURL(path.join(root, manifest.exports)).href);
  assert.equal(plugin?.id, "agent-tasks", "wrong plugin ID");
  assert.equal(typeof plugin.setup, "function", "plugin setup is unavailable");

  const registrations = [];
  await plugin.setup({
    skill: {
      async transform(callback) {
        callback({ add(value) { registrations.push(value); } });
      },
    },
  });
  assert.equal(registrations.length, expectedIds.length, "register every skill exactly once");
  const ids = registrations.map((skill) => skill?.id);
  assert.equal(new Set(ids).size, ids.length, "duplicate skill registration");
  assert.deepEqual([...ids].sort(), [...expectedIds].sort(), "wrong registered skill IDs");

  for (const skill of registrations) {
    const skillPath = path.join(root, "skills", skill.id, "SKILL.md");
    assert.equal(skill.name, skill.id, "skill name must match its ID");
    assert.equal(skill.path, skillPath, "skill must use its installed canonical path");
    assert.equal(fs.realpathSync(skillPath), skillPath, "skill path must remain inside the package");
    // Check and read through one descriptor, so the file cannot be swapped in between.
    const descriptor = fs.openSync(skillPath, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW);
    let source;
    try {
      assert.ok(fs.fstatSync(descriptor).isFile(), "skill must be a regular installed file");
      source = fs.readFileSync(descriptor, "utf8");
    } finally {
      fs.closeSync(descriptor);
    }
    const canonical = fs.readFileSync(path.join(checkout, "skills", skill.id, "SKILL.md"), "utf8");
    assert.ok(source === canonical, "packed skill differs from the tagged checkout");
    const parts = source.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
    assert.ok(parts, "installed skill frontmatter is unavailable");
    const name = parts[1].match(/^name:\s*(.+)$/m)?.[1];
    const description = parts[1].match(/^description:\s*(.+)$/m)?.[1];
    assert.equal(name, skill.id, "installed skill metadata names the wrong skill");
    assert.ok(description?.trim(), "installed skill description is unavailable");
    assert.equal(skill.description, description, "registered description differs from installed skill");
    assert.match(parts[2], /^# .+/m, "installed skill body is unavailable");
    assert.ok(skill.content === parts[2], "registered content differs from installed skill body");
  }
  return { package: manifest.name, version: manifest.version, skills: expectedIds };
}

try {
  assert.equal(process.argv.length, 3, "usage: verify-packed-opencode-plugin.mjs ABSOLUTE_PACKAGE_DIR");
  console.log(JSON.stringify(await verify(process.argv[2])));
} catch (error) {
  console.error(`Packed OpenCode verification failed: ${error.message}`);
  process.exitCode = 1;
}
