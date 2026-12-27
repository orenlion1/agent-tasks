#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const distribution = path.join(root, "plugin");
const diagnosticLabels = {
  missing: "missing",
  unexpected: "unexpected",
  changed: "changed",
  modeChanged: "mode-drifted",
};
const snapshots = [
  ["skills/workflow-artifact-naming/references/workflow-artifact-naming.md",
    "skills/agent-task/references/workflow-artifact-naming.md"],
  ["skills/workflow-artifact-naming/scripts/resolve_artifact_names.py",
    "skills/agent-task/scripts/resolve_artifact_names.py"],
  ["skills/open-edit-close-execute/references/open-edit-close-execute.md",
    "skills/agent-task/references/open-edit-close-execute.md"],
  ["skills/open-edit-close-execute/references/prerequisites.md",
    "skills/agent-task/references/prerequisites.md"],
];
const files = [
  "LICENSE",
  ".claude-plugin/plugin.json",
  ".codex-plugin/plugin.json",
  "skills/doc-storage/LICENSE",
  "skills/doc-storage/SKILL.md",
  "skills/doc-storage/references/storage.md",
  "skills/doc-storage/scripts/doc_storage.py",
  "skills/config-manager/LICENSE",
  "skills/config-manager/SKILL.md",
  "skills/config-manager/agents/openai.yaml",
  "skills/config-manager/references/profile-composition-example.md",
  "skills/config-manager/references/profile-store.md",
  "skills/config-manager/references/split-settings.md",
  "skills/config-manager/scripts/profile_env.py",
  "skills/config-manager/templates/.env.example",
  "skills/config-manager/templates/.settings.example",
  "skills/agent-task/SKILL.md",
  "skills/agent-task/agents/openai.yaml",
  "skills/agent-task/assets/TASK.md",
  "skills/agent-task/assets/prerequisites.md",
  "skills/agent-task/assets/ticket-statuses.md",
  "skills/agent-task/assets/timing-analysis.md",
  "skills/agent-task/assets/completion-report.md",
  "skills/agent-task/references/artifacts.md",
  "skills/agent-task/references/workflow-artifact-naming.md",
  "skills/agent-task/references/analysis-processing.md",
  "skills/agent-task/references/standalone-timing-analysis.md",
  "skills/agent-task/references/build-all.md",
  "skills/agent-task/references/completion-report.md",
  "skills/agent-task/references/shipping.md",
  "skills/agent-task/references/skill-invocation-records.md",
  "skills/agent-task/references/initialization.md",
  "skills/agent-task/references/planning.md",
  "skills/agent-task/references/prerequisites.md",
  "skills/agent-task/references/open-edit-close-execute.md",
  "skills/agent-task/references/specification.md",
  "skills/agent-task/references/visualization-gate.md",
  "skills/agent-task/references/ticket-statuses.md",
  "skills/agent-task/references/tickets.md",
  "skills/agent-task/references/parallel-ticket-orchestration.md",
  "skills/agent-task/references/timing-analysis.md",
  "skills/agent-task/references/turn-logging.md",
  "skills/agent-task/scripts/resolve_task_names.sh",
  "skills/agent-task/scripts/resolve_artifact_names.py",
  "skills/agent-task/scripts/resolve_turn_runtime.py",
  "skills/agent-task/scripts/record_skill_invocations.py",
  "skills/agent-task/scripts/statusline_runtime_evidence.py",
  "skills/agent-task/scripts/collect_local_usage.py",
  "skills/agent-task/scripts/prepare_local_timing_analysis.py",
  "skills/agent-task/scripts/enrich_timing_sequence.py",
  "skills/agent-task/scripts/render_invocation_elapsed.py",
  "skills/agent-task/scripts/retrieve_agento11y_usage.py",
  "skills/agent-task/scripts/timing_presentation.py",
  "skills/agent-task/scripts/validate_timing_analysis.py",
  "skills/agent-task/scripts/validate_traceability.py",
  "skills/agent-task/scripts/validate_completion_report.py",
  "skills/agent-task/scripts/resolve_completion_report_config.py",
  "skills/agent-task/scripts/resolve_timing_analysis_config.py",
  "skills/workflow-artifact-naming/LICENSE",
  "skills/workflow-artifact-naming/SKILL.md",
  "skills/workflow-artifact-naming/agents/openai.yaml",
  "skills/workflow-artifact-naming/references/workflow-artifact-naming.md",
  "skills/workflow-artifact-naming/scripts/resolve_artifact_names.py",
  "skills/open-edit-close-execute/LICENSE",
  "skills/open-edit-close-execute/SKILL.md",
  "skills/open-edit-close-execute/agents/openai.yaml",
  "skills/open-edit-close-execute/references/open-edit-close-execute.md",
  "skills/open-edit-close-execute/references/prerequisites.md",
];

// Check and read through one descriptor, so the file cannot be swapped in between.
// Returns null for a symlink or anything else that is not a regular file.
function readRegular(file) {
  let descriptor;
  try {
    descriptor = fs.openSync(
      file, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
  } catch (error) {
    if (error.code === "ELOOP") return null;
    throw error;
  }
  try {
    const info = fs.fstatSync(descriptor);
    if (!info.isFile()) return null;
    return { bytes: fs.readFileSync(descriptor), executable: info.mode & 0o111 };
  } finally {
    fs.closeSync(descriptor);
  }
}

function snapshotDifferences(sourceRoot) {
  const drift = { missing: [], changed: [], modeChanged: [], notRegular: [] };
  for (const [source, destination] of snapshots) {
    const canonical = readRegular(path.join(sourceRoot, source));
    if (!canonical) {
      drift.notRegular.push(source);
      continue;
    }
    let generated;
    try {
      generated = readRegular(path.join(sourceRoot, destination));
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
      drift.missing.push(destination);
      continue;
    }
    if (!generated) {
      drift.notRegular.push(destination);
      continue;
    }
    if (!canonical.bytes.equals(generated.bytes)) {
      drift.changed.push(destination);
    }
    if (canonical.executable !== generated.executable) {
      drift.modeChanged.push(destination);
    }
  }
  return drift;
}

function syncSnapshots() {
  for (const [source, destination] of snapshots) {
    const canonical = path.join(root, source);
    const generated = path.join(root, destination);
    if (!fs.lstatSync(canonical).isFile()) {
      throw new Error(`Canonical snapshot source must be a regular file: ${source}`);
    }
    try {
      if (!fs.lstatSync(generated).isFile()) {
        throw new Error(`Generated snapshot must be a regular file: ${destination}`);
      }
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
    fs.mkdirSync(path.dirname(generated), { recursive: true });
    fs.copyFileSync(canonical, generated);
    fs.chmodSync(generated, fs.statSync(canonical).mode);
  }
}

function listFiles(directory, prefix = "") {
  if (!fs.existsSync(directory)) return [];
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const relative = path.posix.join(prefix, entry.name);
    return entry.isDirectory()
      ? listFiles(path.join(directory, entry.name), relative)
      : [relative];
  });
}

function differences(sourceRoot = root, distributionRoot = distribution) {
  const allowed = new Set(files);
  const actual = new Set(listFiles(distributionRoot));
  const missing = files.filter((file) => !actual.has(file));
  const unexpected = [...actual].filter((file) => !allowed.has(file)).sort();
  const changed = files.filter((file) => {
    if (!actual.has(file)) return false;
    return !fs.readFileSync(path.join(sourceRoot, file)).equals(
      fs.readFileSync(path.join(distributionRoot, file)),
    );
  });
  const modeChanged = files.filter((file) => {
    if (!actual.has(file)) return false;
    const sourceMode = fs.statSync(path.join(sourceRoot, file)).mode & 0o111;
    const destinationMode = fs.statSync(path.join(distributionRoot, file)).mode & 0o111;
    return sourceMode !== destinationMode;
  });
  return { missing, unexpected, changed, modeChanged };
}

function check({ sourceRoot = root, distributionRoot = distribution } = {}) {
  const snapshotDrift = snapshotDifferences(sourceRoot);
  if (Object.values(snapshotDrift).some((entries) => entries.length > 0)) {
    for (const [kind, entries] of Object.entries(snapshotDrift)) {
      if (entries.length > 0) {
        console.error(`snapshot ${diagnosticLabels[kind] ?? kind}: ${entries.join(", ")}`);
      }
    }
    return 1;
  }
  const drift = differences(sourceRoot, distributionRoot);
  if (Object.values(drift).some((entries) => entries.length > 0)) {
    for (const [kind, entries] of Object.entries(drift)) {
      if (entries.length > 0) {
        console.error(`${diagnosticLabels[kind] ?? kind}: ${entries.join(", ")}`);
      }
    }
    return 1;
  }
  console.log(
    `Plugin distribution matches ${files.length} allowed files: ` +
      "missing=0, unexpected=0, changed=0, mode-drifted=0.",
  );
  return 0;
}

function sync() {
  syncSnapshots();
  fs.rmSync(distribution, { recursive: true, force: true });
  for (const file of files) {
    const source = path.join(root, file);
    const destination = path.join(distribution, file);
    fs.mkdirSync(path.dirname(destination), { recursive: true });
    fs.copyFileSync(source, destination);
    fs.chmodSync(destination, fs.statSync(source).mode);
  }
  console.log(`Wrote pristine plugin distribution with ${files.length} files.`);
}

if (require.main === module) {
  const args = process.argv.slice(2);
  if (args.length > 1 || (args.length === 1 && args[0] !== "--check")) {
    console.error("usage: node scripts/sync-plugin-dist.js [--check]");
    process.exit(2);
  }
  if (args[0] === "--check") process.exit(check());
  sync();
}

module.exports = { check };
