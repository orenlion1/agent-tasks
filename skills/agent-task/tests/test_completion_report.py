#!/usr/bin/env python3
"""Exercise the completion gate against real task/report files and its CLI."""

from pathlib import Path
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_completion_report.py"
HEADINGS = (
    "Original failure", "Root cause and repair scope",
    "Live end-to-end evidence", "Automated verification",
)
REPORT = "# Task summary report\n\n" + "\n\n".join(
    f"## {heading}\n\nObserved evidence with an explicit limitation."
    for heading in HEADINGS
) + "\n"
RELATIVE_REPORT = "docs/reports/REPORT-task-summary-report.md"


class CompletionReportTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "repo"
        self.root.mkdir()
        self.task = self.root / "docs/tasks/TASK-task-summary-report.md"
        self.report = self.root / RELATIVE_REPORT
        self.task.parent.mkdir(parents=True)
        self.report.parent.mkdir(parents=True)
        self.task.write_text(
            "# Task Title: Task summary report\n\n## Supporting Artifacts\n\n"
            f"- `{RELATIVE_REPORT}`\n", encoding="utf-8",
        )
        self.report.write_bytes(REPORT.encode("utf-8"))

    def run_validator(self, task=None, *extra, timeout=10):
        self.assertTrue(SCRIPT.is_file(), "the read-only completion validator is missing")
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--task", str(task or self.task), *extra],
            cwd=self.root, capture_output=True, text=True, timeout=timeout,
        )

    def assert_invalid(self, reason, task=None):
        result = self.run_validator(task)
        self.assertNotEqual(0, result.returncode, result.stdout)
        self.assertIn(reason, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def padded(self, length, fill="x"):
        return REPORT[:-1] + fill * (length - len(REPORT)) + "\n"

    def test_accepts_exactly_8000_and_7999_raw_characters(self):
        for length in (7999, 8000):
            with self.subTest(length=length):
                self.report.write_bytes(self.padded(length).encode("utf-8"))
                result = self.run_validator()
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn(f"{length}/8000 Unicode characters", result.stdout)

    def test_rejects_8001_without_truncating(self):
        source = self.padded(8001).encode("utf-8")
        self.report.write_bytes(source)
        self.assert_invalid("8001")
        self.assertEqual(source, self.report.read_bytes())

    def test_counts_astral_and_combining_unicode_as_code_points(self):
        source = REPORT[:-1] + "😀e\u0301" * 2400 + "\n"
        source += " " * (8000 - len(source))
        self.assertGreater(len(source.encode("utf-8")), 8000)
        self.report.write_bytes(source.encode("utf-8"))
        result = self.run_validator()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("8000/8000 Unicode characters", result.stdout)

    def test_counts_crlf_without_universal_newline_normalization(self):
        source = self.padded(7999).replace("\n", "\r\n")
        self.assertGreater(len(source), 8000)
        self.report.write_bytes(source.encode("utf-8"))
        self.assert_invalid(str(len(source)))

    def test_counts_final_newline(self):
        source = self.padded(8001)
        self.report.write_bytes(source[:-1].encode("utf-8"))
        self.assertEqual(0, self.run_validator().returncode)
        self.report.write_bytes(source.encode("utf-8"))
        self.assert_invalid("8001")

    def test_counts_hidden_markup_links_and_whitespace(self):
        source = REPORT + "\n<!-- " + " " * 7000 + " -->\n[Evidence](https://example.test/result)\n"
        source += "\t" * (8001 - len(source))
        self.report.write_bytes(source.encode("utf-8"))
        self.assert_invalid("8001")

    def test_limit_cannot_be_overridden_on_cli(self):
        result = self.run_validator(None, "--max-characters", "9000")
        self.assertEqual(2, result.returncode)
        self.assertIn("unrecognized arguments", result.stderr)

    def test_shared_ascii_slug_defines_task_and_report_paths(self):
        self.task.rename(self.task.with_name("TASK-caf-api-e2e.md"))
        self.task = self.task.with_name("TASK-caf-api-e2e.md")
        self.report.rename(self.report.with_name("REPORT-caf-api-e2e.md"))
        self.report = self.report.with_name("REPORT-caf-api-e2e.md")
        self.task.write_text(
            "# Task Title: Café & API / E2E\n\n## Supporting Artifacts\n\n"
            "- `docs/reports/REPORT-caf-api-e2e.md`\n", encoding="utf-8",
        )
        result = self.run_validator()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("REPORT-caf-api-e2e.md", result.stdout)

    def test_title_uses_the_shared_legacy_compatible_normalization(self):
        self.task = self.task.rename(self.task.with_name("TASK-file.md"))
        self.report = self.report.rename(self.report.with_name("REPORT-file.md"))
        self.task.write_text(
            "# Task Title: FİLE\n\n## Supporting Artifacts\n\n"
            "- `docs/reports/REPORT-file.md`\n", encoding="utf-8",
        )
        result = self.run_validator()
        self.assertEqual(0, result.returncode, result.stderr)

    def test_title_that_has_no_slug_is_rejected(self):
        self.task.write_text(self.task.read_text().replace("Task summary report", "!!!"), encoding="utf-8")
        self.assert_invalid("empty slug")

    def configure_locations(self, locations):
        path = self.root / "workflow-artifact-naming.json"
        path.write_text(json.dumps({"schema": "workflow-artifact-naming/v1", "locations": locations}) + "\n")
        return path

    def relocate_report(self, relative):
        destination = self.root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        self.report = self.report.rename(destination)
        self.task.write_text(self.task.read_text().replace(RELATIVE_REPORT, relative), encoding="utf-8")

    def test_configured_sibling_report_with_default_task_root_inference(self):
        config = self.configure_locations({"REPORT": "../reports"})
        before = config.read_bytes()
        self.relocate_report("../reports/REPORT-task-summary-report.md")
        result = self.run_validator()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("../reports/REPORT-task-summary-report.md", result.stdout)
        self.assertEqual(before, config.read_bytes())

    def test_configured_sibling_task_and_report_cli_and_api(self):
        config = self.configure_locations({"TASK": "../tasks", "REPORT": "../reports"})
        self.relocate_report("../reports/REPORT-task-summary-report.md")
        destination = self.root.parent / "tasks" / self.task.name
        destination.parent.mkdir()
        self.task = self.task.rename(destination)
        before = config.read_bytes()
        result = self.run_validator(None, "--repository-root", str(self.root))
        self.assertEqual(0, result.returncode, result.stderr)
        spec = importlib.util.spec_from_file_location("configured_completion_validator", SCRIPT)
        validator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validator)
        relative, count = validator.validate(self.task, repository_root=self.root)
        self.assertEqual("../reports/REPORT-task-summary-report.md", relative.as_posix())
        self.assertEqual(len(REPORT), count)
        self.assertEqual(before, config.read_bytes())

    def test_configured_report_still_requires_exact_repository_relative_index(self):
        self.configure_locations({"REPORT": "../reports"})
        self.relocate_report("../reports/REPORT-task-summary-report.md")
        self.task.write_text(self.task.read_text().replace("../reports/", "../../reports/"), encoding="utf-8")
        self.assert_invalid("Supporting Artifacts")

    def test_malformed_location_configuration_is_preserved_and_blocks_validation(self):
        config = self.root / "workflow-artifact-naming.json"
        config.write_bytes(b"{bad settings\n")
        before = config.read_bytes()
        self.assert_invalid("workflow-artifact-naming.json")
        self.assertEqual(before, config.read_bytes())

    def test_recursively_malformed_location_configuration_has_no_traceback(self):
        config = self.root / "workflow-artifact-naming.json"
        before = ("[" * 1100 + "]" * 1100).encode("utf-8")
        config.write_bytes(before)
        result = self.run_validator()
        self.assertEqual(1, result.returncode)
        self.assertIn("Completion report invalid", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(before, config.read_bytes())

    def test_configured_sibling_report_symlink_is_rejected(self):
        self.configure_locations({"REPORT": "../reports"})
        self.relocate_report("../reports/REPORT-task-summary-report.md")
        external = self.root / "unrelated.md"
        self.report.rename(external)
        self.report.symlink_to(external)
        self.assert_invalid("symlink")

    def test_copied_agent_task_validator_works_without_sibling_skill(self):
        copied = self.root.parent / "copied-agent-task"
        shutil.copytree(SCRIPT.parent.parent, copied)
        result = subprocess.run(
            [sys.executable, "-B", str(copied / "scripts/validate_completion_report.py"), "--task", str(self.task)],
            cwd=self.root.parent, capture_output=True, text=True,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn(RELATIVE_REPORT, result.stdout)

    def test_requires_exact_task_filename_for_title(self):
        self.task.write_text(self.task.read_text().replace("Task summary report", "Another task"), encoding="utf-8")
        self.assert_invalid("TASK-another-task.md")

    def test_rejects_task_outside_docs_tasks_placement(self):
        wrong = self.root / "TASK-task-summary-report.md"
        wrong.write_bytes(self.task.read_bytes())
        self.assert_invalid("docs/tasks", wrong)

    def test_requires_one_nonempty_exact_visible_task_title(self):
        original = self.task.read_text()
        for title in ("# Task Title:\n", "## Task Title: Task summary report\n", "# Task Title: Task summary report\n# Task Title: Task summary report\n"):
            with self.subTest(title=title):
                self.task.write_text(title + original.split("\n", 1)[1], encoding="utf-8")
                self.assert_invalid("Task Title")

    def test_hidden_task_title_does_not_establish_identity(self):
        remainder = self.task.read_text().split("\n", 1)[1]
        for wrapper in ("<!--\n{}\n-->", "```md\n{}\n```", "    {}", "<div>\n{}\n</div>"):
            with self.subTest(wrapper=wrapper):
                self.task.write_text(wrapper.format("# Task Title: Task summary report") + remainder, encoding="utf-8")
                self.assert_invalid("Task Title")

    def test_missing_task_and_report_fail_with_diagnostics(self):
        self.report.unlink()
        self.assert_invalid("REPORT-task-summary-report.md")
        self.task.unlink()
        self.assert_invalid("TASK-task-summary-report.md")

    def test_invalid_utf8_fails_for_each_input(self):
        self.report.write_bytes(b"\xff")
        self.assert_invalid("UTF-8")
        self.report.write_bytes(REPORT.encode("utf-8"))
        self.task.write_bytes(b"\xff")
        self.assert_invalid("UTF-8")

    def test_headings_must_be_complete_unique_and_in_order(self):
        variants = (
            REPORT.replace("## Original failure", "## Missing failure"),
            REPORT + "\n## Automated verification\n\nAnother outcome.\n",
            REPORT.replace("## Original failure", "## Swapped").replace(
                "## Automated verification", "## Original failure",
            ).replace("## Swapped", "## Automated verification"),
        )
        for source in variants:
            with self.subTest(source=source):
                self.report.write_bytes(source.encode("utf-8"))
                self.assert_invalid("headings")

    def test_wrong_heading_levels_cannot_fill_required_sections(self):
        self.report.write_bytes(REPORT.replace("## Original failure", "### Original failure").encode("utf-8"))
        self.assert_invalid("headings")

    def test_hidden_headings_cannot_fill_required_sections(self):
        section = "## Live end-to-end evidence\n\nObserved evidence with an explicit limitation."
        for wrapper in ("<!--\n{}\n-->", "~~~md\n{}\n~~~", "    {}", "<div>\n{}\n</div>"):
            with self.subTest(wrapper=wrapper):
                hidden = wrapper.format(section.replace("\n", "\n    ") if wrapper == "    {}" else section)
                self.report.write_bytes(REPORT.replace(section, hidden).encode("utf-8"))
                self.assert_invalid("headings")

    def test_html_cdata_instructions_and_declarations_cannot_supply_headings(self):
        for wrapper in ("<![CDATA[\n{}\n]]>", "<?processing\n{}\n?>", "<!CUSTOM\n{}\n>"):
            with self.subTest(wrapper=wrapper):
                self.report.write_bytes(wrapper.format(REPORT).encode("utf-8"))
                self.assert_invalid("headings")

    def test_unicode_separators_do_not_create_markdown_heading_lines(self):
        for separator in ("\u2028", "\u0085", "\v"):
            with self.subTest(separator=separator):
                self.report.write_bytes(REPORT.replace("\n", separator).encode("utf-8"))
                self.assert_invalid("headings")

    def test_setext_heading_cannot_leave_required_section_scope(self):
        source = REPORT.replace("Observed evidence with an explicit limitation.", "Another document\n======", 1)
        self.report.write_bytes(source.encode("utf-8"))
        self.assert_invalid("headings")

    def test_sections_need_visible_substantive_content(self):
        body = "Observed evidence with an explicit limitation."
        for hidden in ("", "<!-- Verified success -->", "```text\nVerified success\n```", "    Verified success", "<div>Verified success</div>", "### Verification details", "TODO"):
            with self.subTest(hidden=hidden):
                self.report.write_bytes(REPORT.replace(body, hidden, 1).encode("utf-8"))
                self.assert_invalid("substantive")

    def test_reference_definitions_and_titles_are_not_substantive(self):
        for definition in (
            "[hidden]: https://example.test/evidence",
            "[hidden]:\n    https://example.test/evidence",
            "[hidden]:\nhttps://example.test/evidence",
            '[hidden]: https://example.test/evidence\n"Invisible title"',
            "[hidden]: https://example.test/evidence\n  'Invisible title'",
            '[hidden]: https://example.test/evidence "Invisible\nmultiline title"',
            "[hidden\nlabel]: https://example.test/evidence (Invisible title)",
            "[\nfoo\n]: /url",
        ):
            with self.subTest(definition=definition):
                source = REPORT.replace("Observed evidence with an explicit limitation.", definition)
                self.report.write_bytes(source.encode("utf-8"))
                self.assert_invalid("substantive")

    def test_reference_style_images_are_not_substantive(self):
        for image in ("![evidence][image]", "![image][]", "![image]", "![nested [evidence]][image]"):
            with self.subTest(image=image):
                source = REPORT.replace("Observed evidence with an explicit limitation.", image)
                self.report.write_bytes((source + "\n[image]: https://example.test/image.png\n").encode("utf-8"))
                self.assert_invalid("substantive")

    def test_container_reference_definitions_are_not_substantive(self):
        for definition in (
            "> [hidden]: /url", "- [hidden]: /url", "1. [hidden]: /url",
            '> - [hidden]:\n>   /url\n>   "Hidden title"',
            "> [\n> hidden\n> ]: /url", "- [\n  hidden\n  ]: /url",
        ):
            with self.subTest(definition=definition):
                source = REPORT.replace("Observed evidence with an explicit limitation.", definition)
                self.report.write_bytes(source.encode("utf-8"))
                self.assert_invalid("substantive")

    def test_ordinary_quoted_list_and_ordered_prose_remains_valid(self):
        for prefix in ("> ", "- ", "1. ", "> - "):
            with self.subTest(prefix=prefix):
                source = REPORT.replace("Observed evidence", prefix + "Observed [evidence][result]")
                source += "\n[result]: https://example.test/evidence\n"
                self.report.write_bytes(source.encode("utf-8"))
                result = self.run_validator()
                self.assertEqual(0, result.returncode, result.stderr)

    def test_escaped_destinations_do_not_cause_exponential_backtracking(self):
        for pairs in (25, 100):
            with self.subTest(pairs=pairs):
                literal = "[hidden]: " + "\\a" * pairs + " invalid title"
                self.report.write_bytes(REPORT.replace("Observed evidence with an explicit limitation.", literal).encode("utf-8"))
                result = self.run_validator(timeout=2)
                self.assertEqual(0, result.returncode, result.stderr)

    def test_visible_prose_with_reference_links_remains_valid(self):
        source = REPORT.replace("Observed evidence", "Observed [evidence][result]")
        source += '\n[result]:\n  https://example.test/evidence\n  "Recorded result"\n'
        self.report.write_bytes(source.encode("utf-8"))
        result = self.run_validator()
        self.assertEqual(0, result.returncode, result.stderr)

    def test_ordinary_html_blocks_hide_headings_until_blank_line(self):
        for tag in ("</div>", "<div></div>", "<hr>"):
            with self.subTest(tag=tag):
                source = REPORT
                for heading in HEADINGS:
                    source = source.replace(f"## {heading}", f"{tag}\n## {heading}")
                self.report.write_bytes(source.encode("utf-8"))
                self.assert_invalid("headings")

    def test_blank_line_ends_ordinary_html_block(self):
        self.report.write_bytes(("<hr>\n\n" + REPORT).encode("utf-8"))
        result = self.run_validator()
        self.assertEqual(0, result.returncode, result.stderr)

    def test_heading_trailing_ascii_whitespace_remains_valid_and_counted(self):
        source = REPORT
        for heading in HEADINGS:
            source = source.replace(f"## {heading}\n", f"## {heading}  \t\n")
        self.report.write_bytes(source.encode("utf-8"))
        self.task.write_text(self.task.read_text().replace("## Supporting Artifacts\n", "## Supporting Artifacts  \t\n"), encoding="utf-8")
        result = self.run_validator()
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn(f"{len(source)}/8000 Unicode characters", result.stdout)

    def test_exact_index_is_required_under_supporting_artifacts(self):
        original = self.task.read_text()
        for replacement in ("- None.", "- `docs/reports/REPORT-another-task.md`", f"- `{RELATIVE_REPORT.upper()}`"):
            with self.subTest(replacement=replacement):
                self.task.write_text(original.replace(f"- `{RELATIVE_REPORT}`", replacement), encoding="utf-8")
                self.assert_invalid("Supporting Artifacts")

    def test_duplicate_index_or_supporting_heading_is_rejected(self):
        original = self.task.read_text()
        for extra in (f"\n- `{RELATIVE_REPORT}`\n", "\n## Supporting Artifacts\n\n- None.\n"):
            with self.subTest(extra=extra):
                self.task.write_text(original + extra, encoding="utf-8")
                self.assert_invalid("Supporting Artifacts")

    def test_hidden_or_out_of_scope_index_cannot_satisfy_gate(self):
        original = self.task.read_text()
        for wrapper in ("<!--\n{}\n-->", "```md\n{}\n```", "<div>\n{}\n</div>", "## Another section\n\n{}"):
            with self.subTest(wrapper=wrapper):
                self.task.write_text(original.replace(f"- `{RELATIVE_REPORT}`", wrapper.format(f"- `{RELATIVE_REPORT}`")), encoding="utf-8")
                self.assert_invalid("Supporting Artifacts")

    def test_report_symlink_and_directory_symlink_are_rejected(self):
        target = self.root / "external-report.md"
        target.write_bytes(self.report.read_bytes())
        self.report.unlink()
        self.report.symlink_to(target)
        self.assert_invalid("symlink")
        self.report.unlink()
        self.report.parent.rmdir()
        external = self.root / "external-reports"
        external.mkdir()
        (external / self.report.name).write_bytes(REPORT.encode("utf-8"))
        self.report.parent.symlink_to(external, target_is_directory=True)
        self.assert_invalid("symlink")

    def test_task_symlink_is_rejected(self):
        target = self.root / "external-task.md"
        target.write_bytes(self.task.read_bytes())
        self.task.unlink()
        self.task.symlink_to(target)
        self.assert_invalid("symlink")

    def test_case_folded_report_spelling_is_rejected(self):
        self.report.rename(self.report.with_name(self.report.name.lower()))
        self.assert_invalid("case")

    def test_cli_uses_relative_task_path_and_is_read_only(self):
        before = {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        result = self.run_validator(Path("docs/tasks/TASK-task-summary-report.md"))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn(RELATIVE_REPORT, result.stdout)
        after = {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
