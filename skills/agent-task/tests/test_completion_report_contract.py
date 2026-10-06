"""Parent completion reaches the bounded report and protected delivery contract."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class CompletionReportContractTest(unittest.TestCase):
    def test_parent_completion_reaches_shared_report(self):
        skill = (ROOT / 'SKILL.md').read_text()
        shipping = (ROOT / 'references/shipping.md').read_text()
        self.assertIn('[references/completion-report.md](references/completion-report.md)', skill.split('## Completion', 1)[1])
        self.assertIn('[completion-report.md](completion-report.md)', shipping)
        for phase in ('specification', 'planning', 'standalone-timing-analysis'):
            self.assertNotIn('completion-report.md', (ROOT / f'references/{phase}.md').read_text())

    def test_configuration_precedes_generation_and_disabled_preserves_reports(self):
        text = (ROOT / 'references/completion-report.md').read_text()
        self.assertLess(text.index('## Configuration'), text.index('## Report'))
        for phrase in ('Generation defaults to enabled', 'Verified `false`',
                       'preserve existing reports', 'all other completion gates',
                       'invalid/unreadable/unsafe entries block completion'):
            self.assertIn(phrase, text)

    def test_report_contract_preserves_evidence_and_delivery_boundaries(self):
        text = ' '.join((ROOT / 'references/completion-report.md').read_text().split())
        for phrase in ('8,000 Unicode characters', 'complete raw Markdown', 'headless child',
                       'Supporting Artifacts', 'protected pull request', 'read back',
                       'overlapping', 'historical reference reports', 'CI', 'unobserved'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)
        self.assertIn('validate_completion_report.py', text)

if __name__ == '__main__':
    unittest.main()
