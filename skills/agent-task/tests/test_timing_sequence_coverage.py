#!/usr/bin/env python3
"""Raw-event coverage for the task-wide Timing Analysis sequence."""

import importlib.util
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "tests"))
from historical_logs import historical_file
sys.path.pop(0)

SPEC = importlib.util.spec_from_file_location(
    "validate_timing_analysis", ROOT / "scripts" / "validate_timing_analysis.py"
)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)

CUTOFF = "2026-10-02T09:05:00-04:00"
PARTICIPANTS = [
    "participant User", "participant Codex", "participant AgentSkills as Agent Skills",
    "participant LocalChecks as Local Checks", "participant Actions as GitHub Actions",
]
ARROWS = [
    "User->>Codex: Start - task requested",
    "Codex->>AgentSkills: 1m 00s - invoke $agent-skills:using-agent-skills",
    "Codex->>AgentSkills: Same recorded time - invoke $agent-skills:using-agent-skills",
    "Codex->>AgentSkills: 1m 00s - invoke $agent-skills:test-driven-development",
    "Codex->>LocalChecks: 1m 00s - local tests passed",
    "Actions->>Codex: 1m 00s - GitHub Actions passed",
]
ROWS = [
    ("task requested", "09:00:00", "turn start", "User->>Codex", "Start"),
    ("router invoked", "09:01:00", "raw skill invocation", "Codex->>AgentSkills", "1m 00s"),
    ("router invoked again", "09:01:00", "raw skill invocation", "Codex->>AgentSkills", "Same recorded time"),
    ("test skill invoked", "09:02:00", "raw skill invocation", "Codex->>AgentSkills", "1m 00s"),
    ("local tests passed", "09:03:00", "raw verification event", "Codex->>LocalChecks", "1m 00s"),
    ("GitHub Actions passed", "09:04:00", "GitHub check completedAt", "Actions->>Codex", "1m 00s"),
]
SKILLS = [
    (1, "09:01:00", "$agent-skills:using-agent-skills"),
    (2, "09:01:00", "$agent-skills:using-agent-skills"),
    (3, "09:02:00", "$agent-skills:test-driven-development"),
]


def sample(participants=PARTICIPANTS, arrows=ARROWS, rows=ROWS, skills=SKILLS,
           cutoff=CUTOFF):
    table = "\n".join(
        f"| {name} | `2026-10-02T{at}-04:00` | {source} | `{actors}` | {gap} |"
        for name, at, source, actors, gap in rows
    )
    raw = "\n".join(
        f"### Skill invocation {number} — 2026-10-02T{at}-04:00\n\n"
        f"- Invocation: `{name}`\n- Parent: `$agent-task`\n"
        for number, at, name in skills
    )
    return f"""# Agent Task Turn Log: synthetic

Schema: agent-task-turn-log/v1

<!-- agent-task-timing-analysis:start -->
## Timing Analysis

Frozen cutoff: `{cutoff}`.

### Evidence-driven sequence

```mermaid
sequenceDiagram
    {chr(10).join(participants)}
    {chr(10).join(arrows)}
```

| Checkpoint | Exact instant | Source | Participants | Gap from preceding timed checkpoint |
| --- | --- | --- | --- | --- |
{table}

<!-- agent-task-timing-analysis:end -->

## Turn: synthetic-1

- Coding agent: codex

{raw}
"""


class TimingSequenceCoverageTest(unittest.TestCase):
    def check(self, text):
        return validator.validate_sequence_coverage(text)

    def assert_invalid(self, text):
        with self.assertRaises(ValueError):
            self.check(text)

    def bullet_sample(self):
        text = sample()
        for number, at, name in SKILLS:
            heading = (f"### Skill invocation {number} — 2026-10-02T{at}-04:00\n\n"
                       f"- Invocation: `{name}`\n- Parent: `$agent-task`\n")
            prefix = f" {number}:" if number != 2 else ""
            text = text.replace(heading, f"- 2026-10-02T{at}-04:00 Skill invocation{prefix} {name.lstrip('$')}; parent user; outcome applied.\n")
        return text

    def test_timestamped_bullets_require_complete_repeated_invocation_coverage(self):
        text = self.bullet_sample()
        self.check(text)
        self.assert_invalid(text.replace("Same recorded time - invoke $agent-skills:using-agent-skills",
                                         "Same recorded time - omitted skill"))
        self.assert_invalid(text.replace("Codex->>AgentSkills", "User->>AgentSkills"))

    def test_mixed_heading_and_bullet_records_preserve_source_order(self):
        text = self.bullet_sample()
        text = text.replace("- 2026-10-02T09:02:00-04:00 Skill invocation 3: agent-skills:test-driven-development; parent user; outcome applied.",
                            "### Skill invocation 3 — 2026-10-02T09:02:00-04:00\n\n- Invocation: `$agent-skills:test-driven-development`\n")
        self.check(text)
        self.assert_invalid(text.replace("1m 00s - invoke $agent-skills:test-driven-development", "1m 00s - invoke $gcx"))

    def test_timestamped_amendments_keep_skill_coverage_without_inheriting_host(self):
        text = self.bullet_sample().replace("## Turn: synthetic-1", "## Destination amendment: 2026-10-02T09:00:00-04:00")
        text = text.replace("- Coding agent: codex\n", "").replace("Skill invocation 1:", "Skill invocation:")
        self.check(text)
        records = validator._raw_skill_records(text, validator._aware_instant(CUTOFF))
        self.assertEqual([None, None, None], [row[2] for row in records])
        self.assert_invalid(text.replace("Same recorded time - invoke $agent-skills:using-agent-skills", "Same recorded time - missing"))

    def test_fenced_amendment_example_is_not_raw_evidence(self):
        example = ("## Destination amendment: 2026-10-02T09:03:00-04:00\n"
                   "- 2026-10-02T09:03:00-04:00 Skill invocation: gcx; parent user;\n")
        self.check(self.bullet_sample() + "```markdown\n" + example + "```\n")

    def test_future_bullet_does_not_change_frozen_coverage(self):
        self.check(self.bullet_sample() + "- 2026-10-02T09:06:00-04:00 Skill invocation gcx; parent user; outcome applied.\n")

    def test_malformed_bullet_invocation_is_not_silently_dropped(self):
        with self.assertRaises(ValueError):
            validator._raw_skill_invocations(self.bullet_sample().replace("Skill invocation 3:", "Skill invocation three:"),
                                            validator._aware_instant(CUTOFF))

    def test_complete_inventory_accepts_repeated_and_same_time_invocations(self):
        self.check(sample())

    def test_original_colon_heads_and_direct_call_lines_are_fully_checked(self):
        text = sample().replace(" — 2026-", ": 2026-")
        for _, _, name in SKILLS:
            text = text.replace(f"- Invocation: `{name}`\n- Parent: `$agent-task`",
                                f"{name}; invoking parent: $agent-task")
        text = text.replace("- Coding agent: codex", "Coding agent: codex")
        self.check(text)
        wrong_actor = text.replace("Codex->>AgentSkills", "User->>AgentSkills")
        self.assert_invalid(wrong_actor)

    def test_ambiguous_or_unsupported_coding_agent_cannot_disable_actor_checks(self):
        for replacement in ("- Coding agent: codex\n- Coding agent: claude-code",
                            "- Coding agent: unknown"):
            text = sample().replace("- Coding agent: codex", replacement)
            self.assert_invalid(text.replace("Codex->>AgentSkills", "User->>AgentSkills"))

    def test_future_turn_host_does_not_change_frozen_report_validation(self):
        future = """## Turn: future
Coding agent: claude-code
### Skill invocation 4 — 2026-10-03T09:01:00-04:00

- Invocation: `$agent-skills:test-driven-development`
"""
        self.check(sample() + future)
        self.check(sample() + future.replace("Coding agent: claude-code", "Coding agent: claude-code\nCoding agent: unknown"))

    def test_duplicate_coding_agent_fields_in_contributing_turn_are_ambiguous(self):
        self.assert_invalid(sample().replace("- Coding agent: codex", "- Coding agent: codex\n- Coding agent: codex"))

    def mixed_host_sample(self):
        arrows = [*ARROWS]
        arrows[3] = arrows[3].replace("Codex->>", "ClaudeCode->>")
        rows = [*ROWS]
        rows[3] = (*rows[3][:3], "ClaudeCode->>AgentSkills", rows[3][4])
        text = sample(participants=[*PARTICIPANTS, "participant ClaudeCode as Claude Code"], arrows=arrows, rows=rows)
        return text.replace("### Skill invocation 3 —", "## Turn: synthetic-2\nCoding agent: claude-code\n\n### Skill invocation 3 —")

    def test_legitimate_mixed_host_history_uses_per_turn_actor_provenance(self):
        self.check(self.mixed_host_sample())

    def test_mixed_host_invocation_cannot_use_another_turns_actor(self):
        self.assert_invalid(self.mixed_host_sample().replace("ClaudeCode->>AgentSkills", "Codex->>AgentSkills"))

    def test_hidden_report_end_marker_does_not_reclassify_examples_as_raw(self):
        example = f"```markdown\n{validator.END}\n## Turn: fake\n\n### Skill invocation 4 — 2026-10-02T09:03:00-04:00\n\n- Invocation: `$gcx`\n```\n\n"
        self.check(sample().replace("### Evidence-driven sequence", example + "### Evidence-driven sequence", 1))

    def grouped_sample(self):
        names = ["$agent-skills:incremental-implementation", "$agent-skills:test-driven-development",
                 "$agent-skills:git-workflow-and-versioning", "$skill-creator"]
        arrows = [ARROWS[0]] + [
            f"Codex->>AgentSkills: {'1m 00s' if index == 0 else 'Same recorded time'} - invoke {name}"
            for index, name in enumerate(names)] + [ARROWS[4].replace("1m 00s", "2m 00s"), ARROWS[5]]
        rows = [ROWS[0]] + [
            (name, "09:01:00", "raw skill invocation", "Codex->>AgentSkills",
             "1m 00s" if index == 0 else "Same recorded time")
            for index, name in enumerate(names)] + [(*ROWS[4][:4], "2m 00s"), ROWS[5]]
        return sample(arrows=arrows, rows=rows, skills=[]) + (
            "### Skill invocations 7-10: 2026-10-02T09:01:00-04:00\n\n" +
            "\n".join(f"{name}; invoking parent: $agent-skills:using-agent-skills" for name in names) + "\n")

    def test_grouped_original_heads_require_all_ordered_calls(self):
        text = self.grouped_sample()
        self.check(text)
        self.assert_invalid(text.replace("Same recorded time - invoke $skill-creator",
                                         "Same recorded time - invoke $gcx"))

    def test_grouped_cardinality_mismatch_is_invalid_raw_evidence(self):
        text = self.grouped_sample().replace("$skill-creator; invoking parent: $agent-skills:using-agent-skills\n", "")
        with self.assertRaisesRegex(ValueError, "grouped"):
            validator._raw_skill_invocations(text, validator._aware_instant(CUTOFF))

    def test_unsupported_grouped_range_does_not_silently_omit_calls(self):
        with self.assertRaisesRegex(ValueError, "grouped"):
            validator._raw_skill_invocations(self.grouped_sample().replace("7-10:", "7-ten:"),
                                            validator._aware_instant(CUTOFF))

    def test_fenced_examples_and_derived_preludes_are_not_raw_calls(self):
        example = "### Skill invocation 4 — 2026-10-02T09:03:00-04:00\n\n- Invocation: `$gcx`\n"
        for suffix in ("```markdown\n" + example + "```\n", "## Analytics Prelude\n" + example):
            with self.subTest(suffix=suffix):
                self.check(sample() + suffix)

    def test_no_skill_invocations_needs_no_skill_participant(self):
        local_arrow = ARROWS[4].replace("1m 00s", "3m 00s")
        local_row = (*ROWS[4][:4], "3m 00s")
        self.check(sample(
            participants=[p for p in PARTICIPANTS if "AgentSkills" not in p],
            arrows=[ARROWS[0], local_arrow, ARROWS[5]],
            rows=[ROWS[0], local_row, ROWS[5]],
            skills=[],
        ))

    def test_post_cutoff_invocation_does_not_change_frozen_coverage(self):
        self.check(sample(skills=[*SKILLS, (4, "09:06:00", "$gcx")]))

    def test_missing_invocation_arrow_is_rejected(self):
        self.assert_invalid(sample(arrows=[ARROWS[0], *ARROWS[2:]], rows=[ROWS[0], *ROWS[2:]]))

    def test_missing_repeated_invocation_is_rejected(self):
        self.assert_invalid(sample(arrows=[ARROWS[0], ARROWS[1], *ARROWS[3:]],
                                   rows=[ROWS[0], ROWS[1], *ROWS[3:]]))

    def test_undeclared_skill_participant_is_rejected(self):
        self.assert_invalid(sample(participants=[p for p in PARTICIPANTS if "AgentSkills" not in p]))

    def test_skill_invocation_cannot_be_drawn_as_a_provider_interaction(self):
        arrows = [arrow.replace("Codex->>AgentSkills", "Codex->>Jira") for arrow in ARROWS]
        rows = [(*row[:3], row[3].replace("Codex->>AgentSkills", "Codex->>Jira"), row[4])
                for row in ROWS]
        self.assert_invalid(sample(participants=[*PARTICIPANTS, "participant Jira"],
                                   arrows=arrows, rows=rows))

    def test_agent_skills_namespace_uses_its_own_participant(self):
        arrows = [arrow.replace("Codex->>AgentSkills", "Codex->>TelemetrySkills") for arrow in ARROWS]
        rows = [(*row[:3], row[3].replace("Codex->>AgentSkills", "Codex->>TelemetrySkills"), row[4])
                for row in ROWS]
        self.assert_invalid(sample(participants=[*PARTICIPANTS, "participant TelemetrySkills as Telemetry Skills"],
                                   arrows=arrows, rows=rows))

    def test_skill_invocation_must_originate_with_the_recorded_agent(self):
        arrows = [arrow.replace("Codex->>AgentSkills", "Jira->>AgentSkills") for arrow in ARROWS]
        rows = [(*row[:3], row[3].replace("Codex->>AgentSkills", "Jira->>AgentSkills"), row[4])
                for row in ROWS]
        self.assert_invalid(sample(participants=[*PARTICIPANTS, "participant Jira"],
                                   arrows=arrows, rows=rows))

    def test_same_time_skill_order_follows_raw_source_order(self):
        skills = [SKILLS[0], (2, "09:01:00", "$agent-skills:test-driven-development"),
                  (3, "09:02:00", "$agent-skills:using-agent-skills")]
        ordered = [*ARROWS]
        ordered[2] = ordered[2].replace("using-agent-skills", "test-driven-development")
        ordered[3] = ordered[3].replace("test-driven-development", "using-agent-skills")
        self.check(sample(arrows=ordered, skills=skills))
        reordered = [*ordered]
        reordered[1] = ordered[1].replace("using-agent-skills", "test-driven-development")
        reordered[2] = ordered[2].replace("test-driven-development", "using-agent-skills")
        self.assert_invalid(sample(arrows=reordered, skills=skills))

    def test_hidden_heading_mermaid_and_inventory_do_not_replace_visible_evidence(self):
        report = sample().replace(
            "### Evidence-driven sequence",
            "<!--\n### Evidence-driven sequence\n-->\n\n### Evidence-driven sequence", 1,
        )
        report = report.replace(
            "```mermaid\nsequenceDiagram",
            "<!--\n```mermaid\nsequenceDiagram\n    User->>Codex: Start - fake\n```\n-->\n\n"
            "```mermaid\nsequenceDiagram", 1,
        )
        report = report.replace(
            "| Checkpoint | Exact instant | Source | Participants | Gap from preceding timed checkpoint |",
            "<!--\n| Checkpoint | Exact instant | Source | Participants | Gap from preceding timed checkpoint |\n"
            "| --- | --- | --- | --- | --- |\n| fake | `2026-10-02T09:00:00-04:00` | fake | `User->>Codex` | Start |\n"
            "-->\n\n| Checkpoint | Exact instant | Source | Participants | Gap from preceding timed checkpoint |", 1,
        )
        self.check(report)

    def test_coding_agent_alias_is_not_fixed_to_codex(self):
        report = sample().replace("Coding agent: codex", "Coding agent: claude-code")
        report = report.replace("participant Codex", "participant ClaudeCode as Claude Code")
        report = report.replace("->>Codex", "->>ClaudeCode").replace("Codex->>", "ClaudeCode->>")
        self.check(report)
        conflated = report.replace("Actions->>ClaudeCode", "LocalChecks->>ClaudeCode")
        self.assert_invalid(conflated)

    def test_unavailable_coding_agent_keeps_local_and_actions_distinct(self):
        report = sample().replace("Coding agent: codex", "Coding agent: unavailable")
        self.check(report)
        conflated = report.replace("participant LocalChecks as Local Checks",
                                    "participant Checks as Local Checks and GitHub Actions")
        conflated = conflated.replace("    participant Actions as GitHub Actions\n", "")
        conflated = conflated.replace("LocalChecks", "Checks").replace("Actions->>", "Checks->>")
        self.assert_invalid(conflated)

    def test_skill_row_requires_raw_source_and_exact_timestamp(self):
        wrong_source = [*ROWS]
        wrong_source[1] = (*wrong_source[1][:2], "GitHub check completedAt", *wrong_source[1][3:])
        self.assert_invalid(sample(rows=wrong_source))
        wrong_time = [*ROWS]
        wrong_time[1] = (wrong_time[1][0], "09:01:01", *wrong_time[1][2:])
        self.assert_invalid(sample(rows=wrong_time))

    def test_local_checks_and_actions_need_distinct_participants(self):
        arrows = [*ARROWS]
        arrows[-1] = arrows[-1].replace("Actions->>Codex", "LocalChecks->>Codex")
        rows = [*ROWS]
        rows[-1] = (*rows[-1][:3], "LocalChecks->>Codex", rows[-1][4])
        self.assert_invalid(sample(arrows=arrows, rows=rows))

    def test_local_and_actions_sources_require_their_own_named_actors(self):
        actions_arrows = [*ARROWS]
        actions_arrows[-1] = actions_arrows[-1].replace("Actions->>Codex", "Jira->>Codex")
        actions_rows = [*ROWS]
        actions_rows[-1] = (*actions_rows[-1][:3], "Jira->>Codex", actions_rows[-1][4])
        self.assert_invalid(sample(participants=[*PARTICIPANTS, "participant Jira"],
                                   arrows=actions_arrows, rows=actions_rows))
        local_arrows = [*ARROWS]
        local_arrows[-2] = local_arrows[-2].replace("Codex->>LocalChecks", "Codex->>Jira")
        local_rows = [*ROWS]
        local_rows[-2] = (*local_rows[-2][:3], "Codex->>Jira", local_rows[-2][4])
        self.assert_invalid(sample(participants=[*PARTICIPANTS, "participant Jira"],
                                   arrows=local_arrows, rows=local_rows))

    def test_decreasing_checkpoints_are_rejected(self):
        rows = [*ROWS]
        rows[-1] = (rows[-1][0], "09:02:30", *rows[-1][2:])
        self.assert_invalid(sample(rows=rows))

    def test_named_historical_report_uses_the_same_reusable_gate(self):
        report = historical_file("logs/LOG-replace-target-quarter-with-optional-sprint-in-agent-tasks-ticketing.md")
        observed = validator.validate_report(report.read_text(), sequence_coverage=True)
        self.assertIn("timing-analysis", observed)


if __name__ == "__main__":
    unittest.main()
