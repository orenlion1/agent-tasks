"""External publishing must not relocate the feature checkout's working artifacts."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from test_external_docs import docs, repository

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('working_naming', ROOT / 'skills/workflow-artifact-naming/scripts/resolve_artifact_names.py')
naming = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(naming)


class LocalWorkingArtifactsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source = repository(self.root / 'feature', 'https://github.com/example/service')
        self.checkout = repository(self.root / 'delivery-docs', 'https://github.com/example/delivery-docs')
        self.config = self.root / 'external-docs.json'

    def resolve_all(self):
        return {kind: naming.resolve_artifact(self.source, kind, slug='example') for kind in ['TASK', 'SPEC', 'PLAN', 'REPORT', 'LOG']}

    def test_configuring_publication_keeps_all_five_working_locations(self):
        before = self.resolve_all()
        docs.configure(self.source, 'example/delivery-docs', self.config)
        self.assertEqual(before, self.resolve_all())
        self.assertTrue(all(Path(x['absolute_path']).is_relative_to(self.source) for x in before.values()))
        self.assertFalse((self.checkout / 'service').exists())

    def test_existing_location_settings_and_local_log_assets_are_preserved(self):
        settings = self.source / 'workflow-artifact-naming.json'
        settings.write_text(json.dumps({'schema': 'workflow-artifact-naming/v1', 'locations': {'LOG': 'work/records', 'REPORT': 'work/reports'}}))
        before = settings.read_bytes()
        asset = naming.resolve_artifact(self.source, 'SKILLS', slug='example', extension='jsonl', asset=True)
        docs.configure(self.source, 'delivery-docs', self.config)
        self.assertEqual(before, settings.read_bytes())
        self.assertEqual(asset, naming.resolve_artifact(self.source, 'SKILLS', slug='example', extension='jsonl', asset=True))
        self.assertEqual('work/records/assets/example/SKILLS-example.jsonl', asset['path'])

    def test_unavailable_destination_blocks_publication_preflight_but_not_local_work(self):
        docs.configure(self.source, 'delivery-docs', self.config)
        self.checkout.rename(self.root / 'offline')
        working = self.resolve_all()
        with self.assertRaises(docs.DocsError):
            docs.resolve(self.source, self.config)
        self.assertEqual(working, self.resolve_all())
        local = Path(working['LOG']['absolute_path'])
        local.parent.mkdir(parents=True)
        local.write_text('local progress survives publication failure\n')
        self.assertEqual('local progress survives publication failure\n', local.read_text())

    def test_invalid_publication_settings_do_not_corrupt_working_settings(self):
        before = self.resolve_all()
        self.config.write_text('{invalid')
        with self.assertRaises(docs.DocsError):
            docs.resolve(self.source, self.config)
        self.assertEqual(before, self.resolve_all())


if __name__ == '__main__':
    unittest.main()
