"""Behavioral tests for managed external-document publication configuration."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/external-docs/scripts/external_docs.py'
SPEC = importlib.util.spec_from_file_location('external_docs', SCRIPT)
docs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(docs)


def repository(path, remote):
    path.mkdir()
    subprocess.run(['git', 'init', '-q', str(path)], check=True)
    subprocess.run(['git', '-C', str(path), 'remote', 'add', 'origin', remote], check=True)
    return path


class ConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source = repository(self.root / 'feature-worktree', 'git@github.com:example/service.git')
        self.checkout = repository(self.root / 'delivery-docs', 'git@github.com:example/delivery-docs.git')
        self.config = self.root / 'settings/external-docs.json'

    def configure(self, remote='delivery-docs', **kwargs):
        return docs.configure(self.source, remote, config_path=self.config, **kwargs)

    def test_absent_configuration_disables_publication_without_creating_files(self):
        self.assertEqual({'enabled': False}, docs.resolve(self.source, self.config))
        self.assertFalse(self.config.parent.exists())

    def test_bare_name_uses_verified_owner_and_sibling_checkout(self):
        result = self.configure()
        self.assertEqual('https://github.com/example/delivery-docs', result['remote'])
        self.assertEqual('service', result['namespace'])
        self.assertEqual(str(self.checkout / 'service'), result['publication_root'])
        self.assertEqual(0o600, self.config.stat().st_mode & 0o777)
        self.assertEqual(result, docs.resolve(self.source, self.config))

    def test_configure_leaves_local_working_documents_in_place(self):
        working = self.source / 'docs/tasks/TASK-local.md'
        working.parent.mkdir(parents=True)
        working.write_text('local working copy\n')
        self.configure()
        self.assertEqual('local working copy\n', working.read_text())
        self.assertFalse((self.checkout / 'service').exists())

    def test_repeated_identical_configure_preserves_file_bytes_and_timestamp(self):
        self.configure('example/delivery-docs')
        before = (self.config.read_bytes(), self.config.stat().st_mtime_ns)
        self.configure('https://github.com/example/delivery-docs.git')
        self.assertEqual(before, (self.config.read_bytes(), self.config.stat().st_mtime_ns))

    def test_unrelated_source_mapping_is_preserved(self):
        self.config.parent.mkdir()
        other = {'remote': 'https://github.com/example/other-docs', 'checkout': str(self.root / 'other')}
        self.config.write_text(json.dumps({'schema': docs.CONFIG_SCHEMA, 'repositories': {'https://github.com/example/other': other}}))
        self.configure()
        self.assertEqual(other, json.loads(self.config.read_text())['repositories']['https://github.com/example/other'])

    def test_remote_forms_have_one_identity(self):
        values = ['git@github.com:Example/Service.git', 'ssh://git@github.com/Example/Service.git', 'https://github.com/Example/Service']
        self.assertEqual({'https://github.com/example/service'}, {docs.normalize_remote(x) for x in values})

    def test_unsafe_remote_forms_are_rejected(self):
        for value in ['https://example.invalid/example/docs', 'https://github.com/example/docs?token=x', 'http://github.com/example/docs', 'git@github.com:example/../docs', 'https://github.com/example/%2e%2e', '--upload-pack=evil']:
            with self.subTest(value=value), self.assertRaises(docs.DocsError):
                docs.normalize_remote(value)

    def test_duplicate_keys_and_aliases_fail_without_rewriting(self):
        self.config.parent.mkdir()
        entry = {'remote': 'https://github.com/example/delivery-docs', 'checkout': str(self.checkout)}
        for text in ['{"schema":"x","schema":"y"}', json.dumps({'schema': docs.CONFIG_SCHEMA, 'repositories': {'https://github.com/example/service': entry, 'git@github.com:example/service.git': entry}})]:
            self.config.write_text(text)
            with self.assertRaises(docs.DocsError):
                self.configure()
            self.assertEqual(text, self.config.read_text())

    def test_bare_name_requires_a_github_source_owner(self):
        subprocess.run(['git', '-C', str(self.source), 'remote', 'set-url', 'origin', 'https://example.invalid/example/service'], check=True)
        with self.assertRaises(docs.DocsError):
            self.configure()
        self.assertFalse(self.config.exists())

    def test_publication_namespace_cannot_be_an_existing_file(self):
        (self.checkout / 'service').write_text('unrelated user file')
        with self.assertRaises(docs.DocsError):
            self.configure()
        self.assertEqual('unrelated user file', (self.checkout / 'service').read_text())

    def test_malformed_url_uses_the_safe_error_contract(self):
        with self.assertRaises(docs.DocsError):
            docs.normalize_remote('https://' + '[broken/example/docs')

    def test_unknown_configuration_keys_fail_closed(self):
        self.config.parent.mkdir()
        self.config.write_text(json.dumps({'schema': docs.CONFIG_SCHEMA, 'repositories': {}, 'unexpected': True}))
        with self.assertRaises(docs.DocsError):
            self.configure()

    def test_mismatched_existing_checkout_is_never_repointed(self):
        subprocess.run(['git', '-C', str(self.checkout), 'remote', 'set-url', 'origin', 'https://github.com/example/unrelated'], check=True)
        with self.assertRaises(docs.DocsError):
            self.configure()
        self.assertFalse(self.config.exists())
        self.assertIn('unrelated', subprocess.check_output(['git', '-C', str(self.checkout), 'remote', 'get-url', 'origin'], text=True))

    def test_symlinks_and_source_destination_overlap_are_rejected(self):
        alias = self.root / 'alias'
        alias.symlink_to(self.checkout, target_is_directory=True)
        for checkout in [alias, self.source, self.source / 'nested']:
            with self.subTest(checkout=checkout), self.assertRaises(docs.DocsError):
                self.configure(checkout=checkout)
        self.assertFalse(self.config.exists())

    def test_missing_checkout_is_cloned_then_verified_before_settings_write(self):
        target = self.root / 'fresh'
        def fake_clone(remote, path):
            self.assertFalse(self.config.exists())
            repository(Path(path), remote)
        with patch.object(docs, 'clone', side_effect=fake_clone) as cloning:
            result = self.configure(checkout=target)
        self.assertEqual(1, cloning.call_count)
        self.assertEqual(str(target), result['checkout'])
        self.assertEqual(result, docs.resolve(self.source, self.config))

    def test_clone_failure_preserves_previous_settings(self):
        self.configure()
        old = self.config.read_bytes()
        with patch.object(docs, 'clone', side_effect=docs.DocsError('clone failed')):
            with self.assertRaises(docs.DocsError):
                self.configure('example/new-docs')
        self.assertEqual(old, self.config.read_bytes())

    def test_another_settings_writer_cannot_be_overwritten(self):
        self.config.parent.mkdir()
        self.config.write_text(json.dumps({'schema': docs.CONFIG_SCHEMA, 'repositories': {}}))
        before = self.config.read_bytes()
        lock = self.config.with_name(self.config.name + '.lock')
        lock.write_text('owned by another writer')
        with self.assertRaises(docs.DocsError):
            self.configure()
        self.assertEqual(before, self.config.read_bytes())
        self.assertEqual('owned by another writer', lock.read_text())

    def test_configure_is_exposed_as_a_portable_cli(self):
        result = subprocess.run(['python3', str(SCRIPT), 'configure', '--repository-root', str(self.source), '--remote', 'example/delivery-docs', '--config', str(self.config)], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(json.loads(result.stdout)['enabled'])


if __name__ == '__main__':
    unittest.main()
