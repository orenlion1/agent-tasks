#!/usr/bin/env python3
"""Contract for persistent, declarative agentic review-surface configuration."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
STOCK = ROOT / "assets" / "review-surfaces.md"
REFERENCE = ROOT / "references" / "review-surfaces.md"
SHIPPING = ROOT / "references" / "shipping.md"
SKILL = ROOT / "SKILL.md"
README = ROOT.parents[1] / "README.md"
SKILLS_README = ROOT.parent / "README.md"

SURFACE_ID = "github-copilot-pull-request-reviewer"
EXPECTED_FIELDS = {
    "Enabled": "true",
    "Required": "true",
    "Review on push": "true",
    "Review draft pull requests": "false",
    "Ticket status event": "pull-request-opened",
}


def normalized(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class AgenticReviewConfigurationTest(unittest.TestCase):
    def required_text(self, path: Path) -> str:
        self.assertTrue(path.is_file(), f"missing review-surface contract: {path}")
        return path.read_text(encoding="utf-8")

    def stock_surface(self) -> tuple[str, dict[str, str]]:
        text = self.required_text(STOCK)
        self.assertEqual(1, text.count("# Agentic Review Surfaces\n"))
        self.assertEqual(1, text.count("Schema: `agent-task-review-surfaces/v1`"))

        parts = re.split(
            r"^## Surface: `([a-z0-9-]+)`$", text, flags=re.MULTILINE
        )[1:]
        self.assertEqual(2, len(parts), "stock v1 must declare exactly one surface")
        surface_id, body = parts
        field_matches = re.findall(
            r"^- \*\*([^*]+):\*\* `([^`\n]*)`$", body, re.MULTILINE
        )
        field_names = [name for name, _ in field_matches]
        self.assertEqual(
            len(EXPECTED_FIELDS),
            len(field_matches),
            "stock surface must declare exactly the expected number of fields",
        )
        self.assertEqual(
            len(field_names),
            len(set(field_names)),
            "stock surface must not contain duplicate fields",
        )
        fields = dict(field_matches)
        return surface_id, fields

    def reference_section(self, heading: str) -> str:
        text = self.required_text(REFERENCE)
        match = re.search(
            rf"^{re.escape(heading)}\s*$\n(.*?)(?=^## |\Z)",
            text,
            flags=re.MULTILINE | re.DOTALL,
        )
        self.assertIsNotNone(match, f"missing review-surface section: {heading}")
        return match.group(1)

    def enabled_required_matrix(self) -> dict[tuple[str, str], str]:
        section = self.reference_section("## Local Enabled and Required Matrix")
        table_lines = [line for line in section.splitlines() if line.startswith("|")]
        self.assertGreaterEqual(len(table_lines), 6, "matrix must have four data rows")

        rows = [
            [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
            for line in table_lines
        ]
        self.assertEqual(["Enabled", "Required"], rows[0][:2])

        matrix: dict[tuple[str, str], str] = {}
        for cells in rows[2:]:
            key = (cells[0].lower(), cells[1].lower())
            self.assertNotIn(key, matrix, f"duplicate matrix row: {key}")
            matrix[key] = " ".join(cells[2:]).lower()
        return matrix

    def test_stock_has_one_declarative_github_copilot_surface(self) -> None:
        surface_id, fields = self.stock_surface()

        self.assertEqual(SURFACE_ID, surface_id)
        self.assertEqual(EXPECTED_FIELDS, fields)

    def test_stock_metadata_cannot_embed_an_executable_or_endpoint(self) -> None:
        text = self.required_text(STOCK)
        _, fields = self.stock_surface()

        self.assertEqual(set(EXPECTED_FIELDS), set(fields))
        self.assertNotIn("```", text)
        for forbidden_field in (
            "Command",
            "Arguments",
            "Executable",
            "Shell",
            "Endpoint",
            "Bot node ID",
        ):
            with self.subTest(forbidden_field=forbidden_field):
                self.assertNotIn(f"**{forbidden_field}:**", text)

    def test_reference_seeds_once_without_clobbering_user_configuration(self) -> None:
        contract = normalized(REFERENCE) if REFERENCE.is_file() else ""
        self.assertTrue(contract, f"missing review-surface contract: {REFERENCE}")

        for phrase in (
            "`~/.config/agent-task/review-surfaces.md`",
            "[../assets/review-surfaces.md](../assets/review-surfaces.md)",
            "exclusive no-clobber create",
            "copy the stock file byte-for-byte",
            "read the newly created persistent file back",
            "byte-for-byte equal",
            "any filesystem entry already exists",
            "never overwrite, merge, reset, refresh, or implicitly migrate",
            "Installation, update, and reinstall",
            "read only the persistent configuration",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_reference_validates_the_complete_declarative_schema_before_use(self) -> None:
        contract = normalized(REFERENCE) if REFERENCE.is_file() else ""
        self.assertTrue(contract, f"missing review-surface contract: {REFERENCE}")

        for phrase in (
            "`agent-task-review-surfaces/v1`",
            f"`{SURFACE_ID}`",
            "exactly one",
            "unknown",
            "duplicate",
            "malformed boolean",
            "`pull-request-opened`",
            "before any external review",
            "untrusted data",
            "cannot grant",
            "command",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_invalid_configuration_blocks_shipping_instead_of_becoming_a_skip(self) -> None:
        contract = normalized(REFERENCE) if REFERENCE.is_file() else ""

        for phrase in (
            "blocks the current shipping phase",
            "must not be treated as disabled, optional, or not applicable",
            "must not proceed to merge",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_applicability_depends_on_the_pr_host_not_the_agent_host(self) -> None:
        contract = normalized(REFERENCE) if REFERENCE.is_file() else ""
        self.assertTrue(contract, f"missing review-surface contract: {REFERENCE}")

        for phrase in (
            "pull request hosted on `github.com`",
            "agent host",
            "does not determine applicability",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_non_github_or_missing_pr_skips_without_weakening_local_gates(self) -> None:
        review = normalized(REFERENCE) if REFERENCE.is_file() else ""
        shipping = normalized(SHIPPING)
        combined = f"{review} {shipping}"

        for phrase in (
            "not hosted on `github.com`",
            "no pull request exists",
            "not applicable",
            "skip external dispatch and waiting",
            "`Required: true` does not turn non-applicability into a blocker",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, combined)

        for mandatory_gate in (
            "local",
            "code-review-and-quality",
            "tests",
            "branch protection",
            "review findings",
        ):
            with self.subTest(mandatory_gate=mandatory_gate):
                self.assertIn(mandatory_gate, combined)
        self.assertIn("never weaken", combined)

    def test_enabled_required_matrix_binds_each_combination_to_its_outcome(self) -> None:
        matrix = self.enabled_required_matrix()
        self.assertEqual(
            {
                ("false", "false"),
                ("false", "true"),
                ("true", "false"),
                ("true", "true"),
            },
            set(matrix),
        )

        expected_terms = {
            ("false", "false"): ("skip", "do not wait", "non-blocking"),
            ("false", "true"): (
                "skip",
                "do not wait",
                "required is inert",
                "non-blocking",
            ),
            ("true", "false"): (
                "dispatch",
                "bounded best effort",
                "non-blocking",
            ),
            ("true", "true"): (
                "dispatch",
                "wait",
                "submitted exact-head review",
                "block merge",
            ),
        }
        for combination, terms in expected_terms.items():
            with self.subTest(combination=combination):
                for term in terms:
                    self.assertIn(term, matrix[combination])

        section = self.reference_section("## Local Enabled and Required Matrix")
        self.assertIn("Local review remains mandatory for every row", section)

    def test_push_and_draft_flags_control_local_dispatch_not_github_policy(self) -> None:
        contract = normalized(REFERENCE) if REFERENCE.is_file() else ""
        self.assertTrue(contract, f"missing review-surface contract: {REFERENCE}")

        for phrase in (
            "local dispatch behavior",
            "`Review on push: true`",
            "proactively dispatch for each new head",
            "`Review on push: false`",
            "do not proactively dispatch solely because the head changed",
            "final exact-head gate remains independent",
            "`Review draft pull requests: true`",
            "may dispatch while the pull request is a draft",
            "`Review draft pull requests: false`",
            "defer dispatch until the pull request is ready for review",
            "do not configure GitHub automatic review",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_github_automatic_review_is_an_independent_provider_setting(self) -> None:
        contract = normalized(REFERENCE) if REFERENCE.is_file() else ""
        self.assertTrue(contract, f"missing review-surface contract: {REFERENCE}")

        for phrase in (
            "independently configured GitHub automatic review",
            "may request a review before this workflow",
            "local fields do not enable, disable, or mutate",
            "can still run when local dispatch is skipped",
            "personal, repository, organization, or enterprise",
            "observe and deduplicate",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, contract)

    def test_shipping_loads_review_configuration_before_provider_work(self) -> None:
        skill = self.required_text(SKILL)
        shipping = self.required_text(SHIPPING)
        ship_dispatch = skill.split("- For `ship`, read", 1)[1].split(
            "- For `build-all`", 1
        )[0]

        self.assertIn(
            "[references/review-surfaces.md](references/review-surfaces.md)",
            ship_dispatch,
        )
        self.assertLess(
            ship_dispatch.index("references/review-surfaces.md"),
            ship_dispatch.index("references/tickets.md"),
        )
        self.assertIn("[review-surfaces.md](review-surfaces.md)", shipping)
        self.assertIn("before any external review", normalized(SHIPPING))

    def test_public_guides_show_safe_enable_and_disable_edits(self) -> None:
        for guide in (README, SKILLS_README):
            text = normalized(guide)
            with self.subTest(guide=guide.relative_to(ROOT.parents[1])):
                self.assertIn("`~/.config/agent-task/review-surfaces.md`", text)
                self.assertIn("`Enabled: true`", text)
                self.assertIn("`Enabled: false`", text)
                self.assertIn("GitHub Copilot", text)
                self.assertIn("never overwritten", text)
                self.assertIn("does not", text)
                self.assertIn("policy", text)
                self.assertIn("Automatic Copilot code review", text)
                self.assertIn("Settings", text)
                self.assertIn("Rulesets", text)
                self.assertIn("Automatically request Copilot code review", text)
                self.assertIn("disable", text.lower())


if __name__ == "__main__":
    unittest.main()
