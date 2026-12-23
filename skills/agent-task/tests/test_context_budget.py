#!/usr/bin/env python3
"""Keeps the context-window load of the loaded skill files below a recorded budget."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
LOADED = [
    ROOT / "SKILL.md",
    *sorted((ROOT / "assets").glob("*.md")),
    *sorted((ROOT / "references").glob("*.md")),
]
# Measured total after the complete worktree-state audit, no-start placeholder additions, and
# post-checkout IDE launch contract, executable terminal/redaction boundary, canonical path handling,
# documented read-back capability gate, persisted verification guard, optional degraded launch
# outcome, providerless launch acceptance, wide angled Gantt layout guardrails, and the verified
# external-blocker Jira projection contract, including resolved configured-target guidance, the
# unavailable-required-transition fail-closed case, durable event identity, canonical blocker
# normalization/hash, explicit last-verified recovery state, executable boundary/negative-case
# evidence, and persisted retry recovery records. The
# protected pull-request merge ref also includes
# the current main-branch turn-logging reference, optional Sprint ticketing, and the
# pre-cutoff sequence inventory and skill-invocation coverage procedure. It now also includes the
# structured skill-invocation record contract: its schema, two evidence sources, identity rules,
# no-lifecycle-mode extractor procedure, extracted-evidence precision, and stated coverage
# boundaries. It now also includes the Claude Code originating-turn capture opt-in: the packaged
# statusline evidence writer, its one-line settings entry, the plugin-upgrade and retention costs
# that come with it, the model-less hook fallback, and the transcript_path usage-binding
# derivation with its live-session caveat. It now also includes the two host conditions that decide
# whether token usage is reportable at all: transcript persistence, which a child-session marker
# turns off, and the task_command binding proof that admits a turn's responses. It now also
# includes the third condition, context capacity: the window a transcript never records, the
# operator-supplied runtime root that carries it, the prompt-identity join to the bound turn, and
# the named gap for every payload that cannot become an observation.
# This is the exact measured total, with no spare bytes.
BUDGET_BYTES = 212_425


class ContextBudgetTest(unittest.TestCase):
    def test_loaded_skill_files_stay_within_the_recorded_byte_budget(self) -> None:
        sizes = {path.relative_to(ROOT).as_posix(): path.stat().st_size for path in LOADED}
        total = sum(sizes.values())
        self.assertLessEqual(
            total, BUDGET_BYTES, f"loaded skill files total {total} bytes: {sizes}"
        )


if __name__ == "__main__":
    unittest.main()
