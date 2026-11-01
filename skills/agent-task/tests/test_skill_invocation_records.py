#!/usr/bin/env python3
"""Behavior checks for the structured skill-invocation record and its extractor."""

import ast
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "record_skill_invocations.py"
SCHEMA = "agent-task-skill-invocations/v1"
SLUG = "guaranteed-structured-codex-skill-invocation-records"
TURN = "22222222-2222-4222-8222-a22222222222"
# A sample of real skill names from several catalogs. The helper's own schema prefix
# intentionally contains the plugin name, so this sample excludes `agent-task` itself
# and checks the catalog names an allowlist would otherwise have to enumerate.
CATALOG_NAMES = (
    "using-agent-skills", "spec-driven-development", "planning-and-task-breakdown",
    "test-driven-development", "code-review-and-quality", "safe-git-get-latest",
    "workflow-artifact-naming", "open-edit-close-execute", "skill-creator", "imagegen",
)


def load_module():
    spec = importlib.util.spec_from_file_location("record_skill_invocations", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SkillInvocationRecordTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.record = self.root / "SKILLS-record.jsonl"

    # -- helpers ---------------------------------------------------------------

    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *arguments],
            capture_output=True, text=True, timeout=60,
        )

    def append(self, skill, parent, *, invocation, parent_invocation=None, mode="build-all",
               timestamp=None, outcome="applied", turn=TURN, slug=SLUG, record=None):
        arguments = [
            "append", "--record", str(record or self.record), "--task-slug", slug,
            "--turn-id", turn, "--invocation-id", invocation, "--skill", skill,
            "--parent", parent, "--mode", mode, "--outcome", outcome,
            "--coding-host", "codex",
        ]
        if parent_invocation is not None:
            arguments += ["--parent-invocation-id", parent_invocation]
        if timestamp is not None:
            arguments += ["--timestamp", timestamp]
        return self.run_cli(*arguments)

    def events(self, path=None):
        text = (path or self.record).read_text(encoding="utf-8")
        return [json.loads(line) for line in text.splitlines() if line.strip()]

    def rollout(self, skills, *, reads, session="01a10000-0000-7000-8000-a00000000012",
                roots=None, name="rollout.jsonl"):
        """Write a synthetic Codex rollout.

        `skills` maps a catalog skill name to an `rN/<directory>/SKILL.md` short path.
        `reads` is an ordered list of command strings that the session executed.
        """
        roots = roots or {}
        lines = [{"type": "session_meta", "payload": {"id": session}}]
        catalog = ["<skills_instructions>", "## Skills", "### Skill roots"]
        catalog += [f"- `{alias}` = `{path}`" for alias, path in roots.items()]
        catalog.append("### Available skills")
        catalog += [f"- {skill}: Does a thing. (file: {short})" for skill, short in skills.items()]
        catalog.append("</skills_instructions>")
        lines.append({
            "timestamp": "2026-11-01T18:08:22.709Z", "ordinal": 4,
            "type": "response_item",
            "payload": {"type": "message", "role": "developer",
                        "content": [{"type": "input_text", "text": "\n".join(catalog)}]},
        })
        for index, command in enumerate(reads):
            lines.append({
                "timestamp": f"2026-11-01T18:1{index}:00.000Z", "ordinal": 100 + index,
                "type": "response_item",
                "payload": {"type": "custom_tool_call", "name": "exec",
                            "input": f'tools.exec_command({{cmd:"{command}"}})'},
            })
        path = self.root / name
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        return path

    # -- append: schema, order, identity ---------------------------------------

    def test_append_creates_the_record_with_the_schema_and_first_sequence(self):
        result = self.append("$agent-task", "user", invocation="inv-root")
        self.assertEqual(0, result.returncode, result.stderr)
        event, = self.events()
        self.assertEqual(SCHEMA, event["schema"])
        self.assertEqual(1, event["sequence"])
        self.assertEqual("skill-invocation", event["event"])
        self.assertEqual("turn-boundary", event["source"])
        self.assertEqual("lifecycle-turn", event["coverage"]["guarantee"])
        self.assertEqual("$agent-task", event["skill"])
        self.assertEqual("user", event["parent"])
        self.assertEqual(SLUG, event["task_slug"])
        self.assertEqual(TURN, event["turn_id"])
        self.assertEqual("inv-root", event["invocation_id"])
        self.assertIsNone(event["parent_invocation_id"])
        self.assertEqual("applied", event["outcome"])

    def test_append_records_the_invocation_tree_in_execution_order_with_parents(self):
        tree = [
            ("$agent-task", "user", "inv-root", None),
            ("$router", "$agent-task", "inv-router", "inv-root"),
            ("$selected", "$router", "inv-selected", "inv-router"),
            ("$sub", "$selected", "inv-sub", "inv-selected"),
        ]
        for skill, parent, invocation, parent_invocation in tree:
            result = self.append(skill, parent, invocation=invocation,
                                 parent_invocation=parent_invocation)
            self.assertEqual(0, result.returncode, result.stderr)
        events = self.events()
        self.assertEqual([1, 2, 3, 4], [event["sequence"] for event in events])
        self.assertEqual([item[0] for item in tree], [event["skill"] for event in events])
        self.assertEqual([item[1] for item in tree], [event["parent"] for event in events])
        self.assertEqual([item[3] for item in tree],
                         [event["parent_invocation_id"] for event in events])

    def test_append_preserves_the_existing_bytes_of_the_record(self):
        self.append("$first", "user", invocation="inv-1")
        before = self.record.read_bytes()
        self.append("$second", "$first", invocation="inv-2", parent_invocation="inv-1")
        self.assertTrue(self.record.read_bytes().startswith(before))

    def test_append_rejects_a_task_slug_mismatch(self):
        self.append("$first", "user", invocation="inv-1")
        result = self.append("$second", "$first", invocation="inv-2", slug="other-task")
        self.assertEqual(2, result.returncode)
        self.assertIn("task_slug", result.stderr)
        self.assertEqual(1, len(self.events()))

    def test_append_rejects_a_turn_identity_mismatch(self):
        self.append("$first", "user", invocation="inv-1")
        result = self.append("$second", "$first", invocation="inv-2", turn="another-turn")
        self.assertEqual(2, result.returncode)
        self.assertIn("turn_id", result.stderr)
        self.assertEqual(1, len(self.events()))

    def test_append_rejects_a_timestamp_earlier_than_the_last_event(self):
        self.append("$first", "user", invocation="inv-1",
                    timestamp="2026-11-01T15:00:00-05:00")
        result = self.append("$second", "$first", invocation="inv-2",
                             timestamp="2026-11-01T14:59:59-05:00")
        self.assertEqual(2, result.returncode)
        self.assertIn("recorded_at", result.stderr)
        self.assertEqual(1, len(self.events()))

    def test_append_records_a_rejected_or_failed_outcome_verbatim(self):
        for outcome in ("rejected", "unavailable", "failed"):
            with self.subTest(outcome=outcome):
                record = self.root / f"{outcome}.jsonl"
                result = self.append("$skill", "user", invocation="inv-1",
                                     outcome=outcome, record=record)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(outcome, self.events(record)[0]["outcome"])

    def test_append_rejects_an_unknown_outcome(self):
        result = self.append("$skill", "user", invocation="inv-1", outcome="probably-fine")
        self.assertNotEqual(0, result.returncode)
        self.assertFalse(self.record.exists())

    def test_append_rejects_a_malformed_existing_record(self):
        self.record.write_text("not json\n", encoding="utf-8")
        result = self.append("$skill", "user", invocation="inv-1")
        self.assertEqual(2, result.returncode)
        self.assertEqual("not json\n", self.record.read_text(encoding="utf-8"))

    # -- validate --------------------------------------------------------------

    def test_validate_accepts_a_well_formed_record(self):
        self.append("$first", "user", invocation="inv-1")
        self.append("$second", "$first", invocation="inv-2", parent_invocation="inv-1")
        result = self.run_cli("validate", "--record", str(self.record))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("2", result.stdout)

    def test_validate_rejects_a_sequence_gap(self):
        self.append("$first", "user", invocation="inv-1")
        events = self.events()
        events[0]["sequence"] = 3
        self.record.write_text(json.dumps(events[0]) + "\n", encoding="utf-8")
        result = self.run_cli("validate", "--record", str(self.record))
        self.assertEqual(2, result.returncode)
        self.assertIn("sequence", result.stderr)

    def test_validate_rejects_an_unknown_schema(self):
        self.append("$first", "user", invocation="inv-1")
        events = self.events()
        events[0]["schema"] = "agent-task-skill-invocations/v2"
        self.record.write_text(json.dumps(events[0]) + "\n", encoding="utf-8")
        result = self.run_cli("validate", "--record", str(self.record))
        self.assertEqual(2, result.returncode)
        self.assertIn("schema", result.stderr)

    def test_validate_rejects_a_decreasing_timestamp(self):
        self.append("$first", "user", invocation="inv-1",
                    timestamp="2026-11-01T15:00:00-05:00")
        self.append("$second", "$first", invocation="inv-2",
                    timestamp="2026-11-01T15:00:05-05:00")
        events = self.events()
        events[1]["recorded_at"] = "2026-11-01T14:00:00-05:00"
        self.record.write_text(
            "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
        result = self.run_cli("validate", "--record", str(self.record))
        self.assertEqual(2, result.returncode)
        self.assertIn("recorded_at", result.stderr)

    # -- extract: the session with no lifecycle mode ---------------------------

    def test_extract_emits_one_event_per_file_backed_skill_without_a_lifecycle_mode(self):
        roots = {"r3": "/opt/plugins/cache/agent-skills/agent-skills/0.6.15/skills"}
        session = self.rollout(
            {"agent-skills:alpha-helper": "r3/alpha-helper/SKILL.md",
             "agent-skills:beta-helper": "r3/beta-helper/SKILL.md"},
            roots=roots,
            reads=[
                "cat /opt/plugins/cache/agent-skills/agent-skills/0.6.15/skills/alpha-helper/SKILL.md",
                "git status --short",
                "cat /opt/plugins/cache/agent-skills/agent-skills/0.6.15/skills/beta-helper/SKILL.md",
            ],
        )
        result = self.run_cli("extract", "--session", str(session))
        self.assertEqual(0, result.returncode, result.stderr)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        self.assertEqual(["agent-skills:alpha-helper", "agent-skills:beta-helper"],
                         [event["skill"] for event in events])
        for event in events:
            self.assertEqual(SCHEMA, event["schema"])
            self.assertEqual("rollout-extract", event["source"])
            self.assertEqual("first-file-read", event["coverage"]["guarantee"])
            self.assertEqual("codex", event["coding_host"])
            self.assertIsNone(event["turn_id"])
            self.assertIsNone(event["mode"])
            self.assertEqual("01a10000-0000-7000-8000-a00000000012",
                             event["evidence"]["session_id"])
            self.assertEqual("skill-file-read", event["evidence"]["kind"])
            self.assertTrue(event["evidence"]["catalog_match"])
            self.assertEqual("plugin-cache", event["evidence"]["root_kind"])

    def test_extract_covers_a_memory_folder_skill_absent_from_the_catalog(self):
        session = self.rollout(
            {}, roots={}, reads=["cat /home/person/.codex/memories/skills/local-helper/SKILL.md"])
        result = self.run_cli("extract", "--session", str(session))
        self.assertEqual(0, result.returncode, result.stderr)
        event, = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        self.assertEqual("local-helper", event["skill"])
        self.assertFalse(event["evidence"]["catalog_match"])
        self.assertEqual("memory-folder", event["evidence"]["root_kind"])

    def test_extract_is_not_bound_to_an_enumerated_list_of_skill_names(self):
        unseen = [f"unseen-{uuid.uuid4().hex[:8]}" for _ in range(3)]
        roots = {"r1": "/home/person/.agents/skills",
                 "r4": "/opt/plugins/cache/other/other/1.2.3/skills"}
        session = self.rollout(
            {f"catalog:{unseen[0]}": f"r1/{unseen[0]}/SKILL.md",
             f"other:{unseen[1]}": f"r4/{unseen[1]}/SKILL.md"},
            roots=roots,
            reads=[
                f"cat /home/person/.agents/skills/{unseen[0]}/SKILL.md",
                f"sed -n '1,40p' /opt/plugins/cache/other/other/1.2.3/skills/{unseen[1]}/SKILL.md",
                f"cat /home/person/.codex/memories/skills/{unseen[2]}/SKILL.md",
            ],
        )
        result = self.run_cli("extract", "--session", str(session))
        self.assertEqual(0, result.returncode, result.stderr)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        self.assertEqual([f"catalog:{unseen[0]}", f"other:{unseen[1]}", unseen[2]],
                         [event["skill"] for event in events])
        self.assertEqual(["user-skills", "plugin-cache", "memory-folder"],
                         [event["evidence"]["root_kind"] for event in events])

    def test_extract_orders_events_by_rollout_ordinal_and_records_the_anchor(self):
        roots = {"r0": "/opt/skills"}
        session = self.rollout(
            {"one": "r0/one/SKILL.md", "two": "r0/two/SKILL.md"},
            roots=roots,
            reads=["cat /opt/skills/two/SKILL.md", "cat /opt/skills/one/SKILL.md"],
        )
        result = self.run_cli("extract", "--session", str(session))
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        self.assertEqual(["two", "one"], [event["skill"] for event in events])
        self.assertEqual([1, 2], [event["sequence"] for event in events])
        self.assertEqual([100, 101], [event["evidence"]["ordinal"] for event in events])
        self.assertEqual("2026-11-01T18:10:00.000Z", events[0]["recorded_at"])

    def test_extract_deduplicates_a_repeated_read_and_names_the_coverage_gaps(self):
        roots = {"r0": "/opt/skills"}
        session = self.rollout(
            {"one": "r0/one/SKILL.md"}, roots=roots,
            reads=["cat /opt/skills/one/SKILL.md", "cat /opt/skills/one/SKILL.md"],
        )
        result = self.run_cli("extract", "--session", str(session))
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        self.assertEqual(1, len(events))
        self.assertEqual(
            ["context-inlined-skill", "repeat-application"],
            sorted(gap for gap in events[0]["coverage"]["gaps"]
                   if gap in ("repeat-application", "context-inlined-skill")))

    def test_extract_redacts_absolute_local_paths(self):
        roots = {"r0": "/home/person/private/skills"}
        session = self.rollout(
            {"one": "r0/one/SKILL.md"}, roots=roots,
            reads=["cat /home/person/private/skills/one/SKILL.md"],
        )
        result = self.run_cli("extract", "--session", str(session))
        self.assertNotIn("/home/person", result.stdout)
        event, = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        self.assertEqual("one/SKILL.md", event["evidence"]["skill_path"])
        self.assertEqual("r0", event["evidence"]["root_alias"])
        self.assertEqual("[REDACTED: local skill root path]", event["evidence"]["root"])

    def test_extract_appends_to_an_existing_record_without_rewriting_it(self):
        self.append("$agent-task", "user", invocation="inv-root")
        before = self.record.read_bytes()
        roots = {"r0": "/opt/skills"}
        session = self.rollout({"one": "r0/one/SKILL.md"}, roots=roots,
                               reads=["cat /opt/skills/one/SKILL.md"])
        result = self.run_cli("extract", "--session", str(session),
                              "--record", str(self.record))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(self.record.read_bytes().startswith(before))
        events = self.events()
        self.assertEqual([1, 2], [event["sequence"] for event in events])
        self.assertEqual(["turn-boundary", "rollout-extract"],
                         [event["source"] for event in events])
        self.assertEqual(
            0, self.run_cli("validate", "--record", str(self.record)).returncode)

    def test_extract_reports_a_session_without_skill_evidence_as_an_empty_record(self):
        session = self.rollout({}, reads=["git status --short"])
        result = self.run_cli("extract", "--session", str(session))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("", result.stdout.strip())

    def test_extract_marks_a_content_read_as_applied(self):
        roots = {"r0": "/opt/skills"}
        commands = ("cat /opt/skills/one/SKILL.md",
                    "sed -n '1,40p' /opt/skills/one/SKILL.md",
                    "git status --short && cat /opt/skills/one/SKILL.md")
        for index, command in enumerate(commands):
            with self.subTest(command=command):
                session = self.rollout({"one": "r0/one/SKILL.md"}, roots=roots,
                                       reads=[command], name=f"read-{index}.jsonl")
                result = self.run_cli("extract", "--session", str(session))
                event, = [json.loads(line) for line in result.stdout.splitlines()
                          if line.strip()]
                self.assertEqual("content-read", event["evidence"]["read_kind"])
                self.assertEqual("applied", event["outcome"])

    def test_extract_marks_a_path_only_mention_as_unavailable(self):
        roots = {"r0": "/opt/skills"}
        commands = ("git diff -- /opt/skills/one/SKILL.md README.md",
                    "rg -n 'pattern' /opt/skills/one/SKILL.md",
                    "codegraph explore '/opt/skills/one/SKILL.md reasons'")
        for index, command in enumerate(commands):
            with self.subTest(command=command):
                session = self.rollout({"one": "r0/one/SKILL.md"}, roots=roots,
                                       reads=[command], name=f"mention-{index}.jsonl")
                result = self.run_cli("extract", "--session", str(session))
                event, = [json.loads(line) for line in result.stdout.splitlines()
                          if line.strip()]
                self.assertEqual("path-reference", event["evidence"]["read_kind"])
                self.assertEqual("unavailable", event["outcome"])

    def test_extract_prefers_a_content_read_over_an_earlier_path_only_mention(self):
        roots = {"r0": "/opt/skills"}
        session = self.rollout(
            {"one": "r0/one/SKILL.md"}, roots=roots,
            reads=["git diff -- /opt/skills/one/SKILL.md", "cat /opt/skills/one/SKILL.md"],
        )
        result = self.run_cli("extract", "--session", str(session))
        event, = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        self.assertEqual("content-read", event["evidence"]["read_kind"])
        self.assertEqual("applied", event["outcome"])
        self.assertEqual(101, event["evidence"]["ordinal"])

    def test_extract_rejects_a_missing_session_file(self):
        result = self.run_cli("extract", "--session", str(self.root / "absent.jsonl"))
        self.assertEqual(2, result.returncode)

    def test_extract_records_an_unavailable_timestamp_and_still_validates(self):
        roots = {"r0": "/opt/skills"}
        session = self.rollout({"one": "r0/one/SKILL.md"}, roots=roots,
                               reads=["cat /opt/skills/one/SKILL.md"])
        rows = [json.loads(line) for line in
                session.read_text(encoding="utf-8").splitlines() if line.strip()]
        rows[-1].pop("timestamp")
        session.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        result = self.run_cli("extract", "--session", str(session),
                              "--record", str(self.record))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("unavailable", self.events()[0]["recorded_at"])
        self.assertEqual(
            0, self.run_cli("validate", "--record", str(self.record)).returncode)

    def test_extract_refuses_to_write_a_record_it_would_make_invalid(self):
        roots = {"r0": "/opt/skills"}
        later = self.rollout({"one": "r0/one/SKILL.md"}, roots=roots,
                             reads=["cat /opt/skills/one/SKILL.md"], name="later.jsonl")
        self.assertEqual(0, self.run_cli("extract", "--session", str(later),
                                         "--record", str(self.record)).returncode)
        before = self.record.read_bytes()
        earlier = self.rollout({"two": "r0/two/SKILL.md"}, roots=roots,
                               reads=["cat /opt/skills/two/SKILL.md"], name="earlier.jsonl")
        rows = [json.loads(line) for line in
                earlier.read_text(encoding="utf-8").splitlines() if line.strip()]
        rows[-1]["timestamp"] = "2026-10-01T10:00:00.000Z"
        earlier.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        result = self.run_cli("extract", "--session", str(earlier),
                              "--record", str(self.record))
        self.assertEqual(2, result.returncode)
        self.assertIn("recorded_at", result.stderr)
        self.assertEqual(before, self.record.read_bytes())

    def test_helper_declares_no_unused_module_constant(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        assigned = [target.id for node in tree.body if isinstance(node, ast.Assign)
                    for target in node.targets if isinstance(target, ast.Name)]
        used = [node.id for node in ast.walk(tree)
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)]
        self.assertEqual([], sorted({name for name in assigned if name not in used}))

    # -- name independence and script conventions ------------------------------

    def test_helper_code_contains_no_literal_catalog_skill_name(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        docstrings = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                body = getattr(node, "body", [])
                if (body and isinstance(body[0], ast.Expr)
                        and isinstance(body[0].value, ast.Constant)
                        and isinstance(body[0].value.value, str)):
                    docstrings.add(id(body[0].value))
        constants = [node.value for node in ast.walk(tree)
                     if isinstance(node, ast.Constant) and isinstance(node.value, str)
                     and id(node) not in docstrings]
        for name in CATALOG_NAMES:
            with self.subTest(name=name):
                self.assertFalse([text for text in constants if name in text],
                                 f"{name} is enumerated in the helper")

    def test_helper_matches_skill_files_by_the_generic_filename(self):
        module = load_module()
        self.assertEqual("SKILL.md", module.SKILL_FILENAME)

    def test_helper_follows_the_repository_script_conventions(self):
        self.assertTrue(SCRIPT.read_text(encoding="utf-8").startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(SCRIPT.stat().st_mode & 0o111)
        helper = subprocess.run([str(SCRIPT), "--help"], capture_output=True, text=True,
                                timeout=60)
        self.assertEqual(0, helper.returncode, helper.stderr)
        for expected in ("append", "extract", "validate"):
            self.assertIn(expected, helper.stdout)


if __name__ == "__main__":
    unittest.main()
