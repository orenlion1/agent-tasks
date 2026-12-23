"""Exercise the shipped storage/profile pair against disposable host repositories."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlunsplit

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/doc-storage/scripts/doc_storage.py'
SPEC = importlib.util.spec_from_file_location('doc_storage', SCRIPT)
docs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(docs)


def repository(path, remote):
    path.mkdir()
    subprocess.run(['git', 'init', '-q', str(path)], check=True)
    subprocess.run(['git', '-C', str(path), 'remote', 'add', 'origin', remote], check=True)
    return path


class StorageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.source = repository(self.root / 'worktree', 'git@github.com:example/service.git')
        self.store = self.root / 'archive folder'
        self.store.mkdir()
        self.installed = self.root / 'installed'
        shutil.copytree(ROOT / 'plugin', self.installed)
        for relative in ['.gitignore', 'profile-manager.json', 'skills/agent-task/assets/TASK.md']:
            target = self.source / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)

    def run_helper(self, script, *args, success=True):
        result = subprocess.run([sys.executable, '-B', self.installed / 'skills' / script,
                                 '--repository-root', self.source, *args],
                                cwd=self.root, capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0)
        return result.stderr

    def profile(self, *args):
        return self.run_helper('profile-manager/scripts/profile_env.py', *args)

    def storage(self, *args, **kwargs):
        return self.run_helper('doc-storage/scripts/doc_storage.py', '--profile', 'team', *args, **kwargs)

    def configure(self, value):
        self.profile('init')
        group = ('settings-set', '--group', 'archive', '--field', 'DOCUMENT_STORAGE=' + value)
        self.profile(*group, '--dry-run')
        self.assertFalse((self.source / '.settings').exists())
        self.profile(*group)
        self.profile('set', '--profile', 'team', '--settings', 'archive')
        self.assertEqual(self.profile('show', '--profile', 'team')['fields']['DOCUMENT_STORAGE'], value)

    def test_installed_plugin_archives_from_workspace_settings_without_a_profile(self):
        self.profile('settings-set', '--group', 'default', '--field',
                     'DOCUMENT_STORAGE=' + self.store.as_uri())
        # Settings for a host with a wider template are reported, not fatal.
        with (self.source / '.settings').open('a') as settings:
            settings.write("SETTINGS__DEFAULT__GENERATE_HTML='enabled'\n")
        self.assertEqual(['GENERATE_HTML'], self.profile('settings-show')['unsupported_settings'])
        info = self.run_helper('doc-storage/scripts/doc_storage.py', 'resolve')
        self.assertEqual((str(self.store), 'service'), (info['root'], info['source_name']))
        task = self.source / 'docs/tasks/TASK-demo.md'
        task.parent.mkdir(parents=True)
        task.write_text('# Demo\n')
        manifest = self.run_helper('doc-storage/scripts/doc_storage.py', 'prepare',
                                   '--file', 'docs/tasks/TASK-demo.md')
        self.assertEqual('service', manifest['archive_prefix'])
        self.assertFalse((self.source / '.env').exists())
        self.assertEqual([], list(self.store.iterdir()))

    def test_installed_profile_and_directory_archive_survive_reinstall(self):
        schema = self.profile('schema')
        self.assertIn('DOCUMENT_STORAGE', [f['field'] for f in schema['fields']])
        legacy = self.source / 'external-docs.json'
        legacy.write_text('invalid legacy mapping')
        self.storage('resolve', success=False)
        self.configure(self.store.as_uri())
        self.assertEqual([], list(self.store.iterdir()))
        settings = [self.source / name for name in ['.env', '.settings', 'profile-manager.json',
                                                    'external-docs.json']]
        before = [file.read_bytes() for file in settings]
        shutil.rmtree(self.installed)
        shutil.copytree(ROOT / 'plugin', self.installed)
        self.assertEqual('directory', self.storage('resolve')['kind'])
        task = self.source / 'docs/TASK-demo.md'
        task.parent.mkdir()
        task.write_text('reviewed')
        snapshot = self.root / 'manifest.json'
        manifest = self.storage('prepare', '--task-name', '2026-12-14-demo', '--file', 'docs/TASK-demo.md')
        snapshot.write_text(json.dumps(manifest))
        self.assertEqual([], list(self.store.iterdir()))
        self.storage('stage', '--manifest', snapshot)
        archived = self.store / 'service/2026-12-14-demo/docs/TASK-demo.md'
        self.assertEqual(task.read_bytes(), archived.read_bytes())
        self.assertTrue(self.storage('verify', '--manifest', snapshot)['verified'])
        archived.write_text('changed')
        self.storage('verify', '--manifest', snapshot, success=False)
        self.assertEqual('reviewed', task.read_text())
        self.assertEqual(before, [file.read_bytes() for file in settings])

    def test_bitbucket_branch_and_checkout_identity(self):
        self.configure('https://bitbucket.org/team/archive/src/stable%2Fdocs/')
        self.storage('resolve', success=False)
        checkout = repository(self.root / 'archive', 'git@ssh.bitbucket.org:team/archive.git')
        info = self.storage('resolve')
        self.assertEqual(('bitbucket', 'stable/docs'), (info['kind'], info['base_branch']))
        subprocess.run(['git', '-C', checkout, 'remote', 'set-url', '--push', 'origin',
                        'git@bitbucket.org:team/other.git'], check=True)
        self.storage('resolve', success=False)

    def test_rejects_unsafe_destinations(self):
        source, remote, _ = docs.source_repository(self.source)
        link = self.root / 'link'
        link.symlink_to(self.store)
        authority = 'user:pass@' + 'github.com'
        for value in (self.source.as_uri(), link.as_uri(), remote, 'file://remote/dir',
                      urlunsplit(('https', authority, '/team/other', '', '')), 'https://github.com/team/../other'):
            with self.subTest(value=value), self.assertRaises(docs.DocsError):
                docs.storage_info(source, remote, value, None)

    def test_storage_does_not_change_working_locations_or_require_online_archive(self):
        config = self.source / 'workflow-artifact-naming.json'
        config.write_text(json.dumps({'schema': 'workflow-artifact-naming/v1',
                                      'locations': {'LOG': 'work/records', 'REPORT': 'work/reports'}}))
        original = config.read_bytes()
        resolver = 'workflow-artifact-naming/scripts/resolve_artifact_names.py'
        before = self.run_helper(resolver, '--locations')
        self.configure(self.store.as_uri())
        self.store.rmdir()
        self.storage('resolve', success=False)
        self.assertEqual(before, self.run_helper(resolver, '--locations'))
        self.assertEqual(original, config.read_bytes())
