"""Exercise the offline coverage check independently of the live ticket provider."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import validate_traceability as gate

SPEC = """## Requirement coverage

| ID | Source revision | Decision | Criterion or reason |
| --- | --- | --- | --- |
| AC-01 | report@14 | required | Show B after refresh. |
| AC-02 | report@14 | excluded | Capacity is separate. |
"""
DIGEST = hashlib.sha256(SPEC.encode()).hexdigest()
PLAN = f"""## Verification map

Spec SHA-256: {DIGEST}

| ID | Ticket ID | Verification |
| --- | --- | --- |
| AC-01 | EX-01 | Assert visible B. |

## Ticket Inventory

| Ticket ID | Summary | Jira key |
| --- | --- | --- |
| EX-01 | Check refresh | [DEMO-1](https://example.org/DEMO-1) |
"""
LIVE = {"DEMO-1": "Goal: refresh\nAC-01: Show B after refresh."}


class Traceability(unittest.TestCase):
    def check(self, spec=SPEC, plan=PLAN, **kw):
        return gate.validate(spec.encode(), {"AC-01": "report@14", "AC-02": "report@14"}, plan, **kw)

    def test_spec_plan_candidate_and_live(self):
        self.assertEqual(self.check(plan=None)["spec_sha256"], DIGEST)
        self.check()
        self.check(candidate={"EX-01": LIVE["DEMO-1"]})
        self.check(readback=LIVE)

    def test_new_guidance_invalidates_reuse(self):
        with self.assertRaisesRegex(ValueError, "revision"):
            gate.validate(SPEC.encode(), {"AC-01": "report@15"})
        with self.assertRaisesRegex(ValueError, "stale"):
            self.check(SPEC.replace("Show B", "Display C"))
        with self.assertRaisesRegex(ValueError, "AC-03"):
            gate.validate(SPEC.encode(), {f"AC-0{i}": "report@14" for i in range(1, 4)})

    def test_coverage_is_total_and_unambiguous(self):
        for old, new in [("AC-02", "AC-01"), ("excluded", "maybe"),
                         ("Capacity is separate.", "Pending"), ("AC-01", "bad")]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                self.check(SPEC.replace(old, new), None)
        for old, new in [("AC-01", "AC-02"), ("EX-01", "EX-09"), ("Assert visible B.", ""),
                         ("AC-01", "AC-099"), ("## Verification map", "## Other")]:
            with self.subTest(new=new), self.assertRaises(ValueError):
                self.check(plan=PLAN.replace(old, new, 1))

    def test_provider_evidence_is_exact_and_never_assumed(self):
        for data in [{}, {"DEMO-2": LIVE["DEMO-1"]}, {"DEMO-1": "AC-01: Show C."},
                     {"DEMO-1": LIVE["DEMO-1"] + "\nAC-01: Show A."},
                     {"DEMO-1": LIVE["DEMO-1"] + "\nAC-02: Load test."}]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.check(readback=data)
        pending = PLAN.replace("[DEMO-1](https://example.org/DEMO-1)", "Pending Jira sync")
        self.check(plan=pending)
        with self.assertRaises(ValueError):
            self.check(plan=pending, readback=LIVE)

    def test_late_requirement_needs_a_test_and_fresh_ticket_evidence(self):
        sources = {"AC-01": "report@14", "AC-02": "report@14", "AC-03": "guide@2"}
        with self.assertRaisesRegex(ValueError, "missing source IDs"):
            gate.validate(SPEC.encode(), sources)
        spec = (SPEC + "| AC-03 | guide@2 | required | Reject a stale response. |\n").encode()
        plan = PLAN.replace(DIGEST, hashlib.sha256(spec).hexdigest())
        with self.assertRaisesRegex(ValueError, "unmapped"):
            gate.validate(spec, sources, plan)
        plan = plan.replace("## Ticket Inventory", "| AC-03 | EX-01 | Replay A after B. |\n\n## Ticket Inventory")
        with self.assertRaisesRegex(ValueError, "drift"):
            gate.validate(spec, sources, plan, readback=LIVE)
        gate.validate(spec, sources, plan, readback={
            "DEMO-1": LIVE["DEMO-1"] + "\nAC-03: Reject a stale response."})

    def test_multiple_tickets_and_duplicate_or_invalid_keys(self):
        plan = PLAN.replace("## Ticket Inventory", "| AC-01 | EX-02 | Retry. |\n\n## Ticket Inventory")
        plan += "| EX-02 | Retry | DEMO-2 |\n"
        self.check(plan=plan, readback={**LIVE, "DEMO-2": LIVE["DEMO-1"]})
        for key in ("DEMO-1", "Pending", ""):
            with self.assertRaises(ValueError):
                self.check(plan=plan.replace("DEMO-2", key))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            gate.unique([("DEMO-1", "old"), ("DEMO-1", "new")])

    def test_invocation_is_required_at_phase_and_ticket_boundaries(self):
        refs = Path(__file__).resolve().parents[1] / "references"
        for name in ("visualization-gate.md", "tickets.md"):
            self.assertIn("validate_traceability.py", (refs / name).read_text())
        for flag in ("--candidate", "--readback"):
            self.assertIn(flag, (refs / "tickets.md").read_text())

class LinkedRequirements(unittest.TestCase):
    def setUp(self):
        self.sources = {"AC-01": "ci@16", "AC-02": "fix@16"}
        self.review = {"roots": ["ci@16"], "sections": {
            "ci@16": {"url": "https://example.org/doc#ci",
                      "html": '<a href="#fix">Candidate cases</a>'},
            "fix@16": {"url": "https://example.org/doc#fix",
                       "html": 'Deny storage. <a href="#ci">Return</a><a href="guide">Guide</a>',
                       "context": {"guide": "Background on the browser API."}}}}

    def test_omitted_candidate_cases_fail_even_with_matching_top_level_ids(self):
        del self.review["sections"]["fix@16"]
        with self.assertRaisesRegex(ValueError, "fix"):
            gate.review_links(self.review, {"AC-01": "ci@16"})

    def test_cycles_and_context_are_bounded(self):
        self.assertEqual(gate.review_links(self.review, self.sources), 3)
        self.review["sections"]["fix@16"]["html"] += '<a href="#extra">More cases</a>'
        with self.assertRaisesRegex(ValueError, "extra"):
            gate.review_links(self.review, self.sources)

    def test_missing_inventory_and_stale_or_vague_explanations_fail(self):
        with self.assertRaises(ValueError):
            gate.review_links(self.review, {"AC-01": "ci@16"})
        for reasons in ({"guide": "TBD"}, {"guide": "why", "#ci": "loop"},
                        {"guide": "background", "#gone": "removed"}):
            self.review["sections"]["fix@16"]["context"] = reasons
            with self.assertRaises(ValueError):
                gate.review_links(self.review, self.sources)

    def test_cli_binds_linked_content_to_spec_plan_and_jira(self):
        with tempfile.TemporaryDirectory() as directory:
            review = Path(directory) / "review.json"
            spec = Path(directory) / "spec.md"
            plan = Path(directory) / "plan.md"
            review.write_text(json.dumps(self.review))
            digest = hashlib.sha256(review.read_bytes()).hexdigest()
            spec.write_text(SPEC.replace("report@14", "ci@16", 1).replace("report@14", "fix@16")
                            .replace("excluded | Capacity is separate.", "required | Deny storage.")
                            .replace("coverage\n", f"coverage\n\nReview SHA-256: {digest}\n"))
            plan.write_text(PLAN.replace(DIGEST, hashlib.sha256(spec.read_bytes()).hexdigest())
                            .replace("## Ticket Inventory",
                                     "| AC-02 | EX-01 | Block storage during refresh. |\n\n## Ticket Inventory"))
            args = [sys.executable, gate.__file__, "--review", str(review), "--spec", str(spec),
                    "--plan", str(plan), "--source", "ci@16=AC-01", "--source", "fix@16=AC-02", "--readback"]

            def run(data):
                return subprocess.run(args, input=json.dumps(data), capture_output=True, text=True)

            self.assertIn("acceptance drift", run(LIVE).stderr)
            evidence = {"DEMO-1": LIVE["DEMO-1"] + "\nAC-02: Deny storage."}
            result = run(evidence)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(3, json.loads(result.stdout)["links"])
            review.write_text(review.read_text().replace("Deny storage.", "Also cancel."))
            self.assertIn("stale review digest", run(evidence).stderr)

    def test_unreachable_or_duplicate_sections_fail(self):
        for location in ("https://example.org/doc#ci", "https://example.org/orphan"):
            self.review["sections"]["other@1"] = {"url": location, "html": "Check sign-out."}
            with self.assertRaises(ValueError):
                gate.review_links(self.review, {**self.sources, "AC-03": "other@1"})
