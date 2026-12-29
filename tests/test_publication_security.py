"""Exercise the publication boundary without reading a developer's private file."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PublicationSecurity(unittest.TestCase):
    def test_install_is_pinned_and_respects_other_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'repo'
            repo.mkdir()
            env = dict(os.environ, HOME=tmp, GIT_CONFIG_NOSYSTEM='1')
            for key in ('DISCLOSURE_PRIVATE_FINGERPRINTS', 'DISCLOSURE_PRIVATE_FINGERPRINTS_FILE',
                        'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE'):
                env.pop(key, None)

            def run(*cmd, check=True):
                return subprocess.run(cmd, cwd=repo, env=env, check=check, capture_output=True, text=True)

            run('git', 'init', '-q')
            for name in ('.githooks/pre-push', 'scripts/scan-secrets.sh',
                         'scripts/scan-institutional-data.py', 'scripts/check-public-text',
                         'security/disclosure-policy.json'):
                (repo / name).parent.mkdir(exist_ok=True)
                shutil.copyfile(ROOT / name, repo / name)
            run('git', 'add', '.')
            run('git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                'commit', '-qm', 'Reviewed policy')
            installer = ('bash', str(ROOT / 'scripts/install-disclosure-hook.sh'), 'HEAD')
            run('git', 'config', 'core.hooksPath', 'existing')
            self.assertNotEqual(run(*installer, check=False).returncode, 0)
            self.assertEqual(run('git', 'config', 'core.hooksPath').stdout.strip(), 'existing')
            run('git', 'config', '--unset', 'core.hooksPath')
            (repo / '.githooks/pre-push').write_text('edited')
            run(*installer)
            bundle = Path(run('git', 'config', 'core.hooksPath').stdout.strip())
            self.assertEqual((bundle / 'pre-push').read_bytes(), (ROOT / '.githooks/pre-push').read_bytes())
            self.assertTrue(os.access(bundle / 'pre-push', os.X_OK))

    def test_fingerprints_stay_private_and_are_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'input'
            target = Path(tmp) / 'output'
            source.write_text('Synthetic example\nAlias\n')
            cmd = ['python3', str(ROOT / 'scripts/generate_disclosure_fingerprints.py'),
                   str(source), str(target), '--token-line', '2']
            result = subprocess.run(cmd, check=True, capture_output=True)
            original = target.read_bytes()
            self.assertNotIn(b'Synthetic', result.stdout + result.stderr + original)
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(original)[1]['match'], 'token')
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(target.read_bytes(), original)

    def test_trusted_execution_is_separate_from_candidate(self):
        workflow = (ROOT / '.github/workflows/trusted-disclosure.yml').read_text()
        for guard in ("github.repository_id == '1509237323'", "github.ref == 'refs/heads/main'",
                      "github.event.workflow_run.path == '.github/workflows/security.yml'",
                      'git init --quiet --bare', 'persist-credentials: false',
                      'statuses: write', 'statuses/$CANDIDATE_SHA', 'state=failure',
                      'bash scripts/scan-secrets.sh', '--require-private-fingerprints'):
            self.assertIn(guard, workflow)
        self.assertNotIn('pull_request_target', workflow)
        self.assertNotIn('download-artifact', workflow)
        self.assertEqual(workflow.count('actions/checkout@'), 1)
        for name in ('tests', 'security', 'release'):
            text = (ROOT / f'.github/workflows/{name}.yml').read_text()
            self.assertIn('persist-credentials: false', text)
            self.assertNotIn('DISCLOSURE_PRIVATE_FINGERPRINTS', text)
        self.assertIn('git merge-base --is-ancestor HEAD refs/remotes/origin/main',
                      (ROOT / '.github/workflows/release.yml').read_text())

    def test_every_workflow_pins_actions_and_limits_job_time(self):
        for path in (ROOT / '.github/workflows').glob('*.y*ml'):
            with self.subTest(workflow=path.name):
                text = path.read_text(encoding='utf-8')
                for action in re.findall(r'^\s*(?:- )?uses:\s*(\S+)', text, re.M):
                    self.assertRegex(action, r'^(?:actions|github)/[\w./-]+@[0-9a-f]{40}$')
                jobs = re.split(r'^  [\w-]+:\n', text.split('\njobs:\n', 1)[1], flags=re.M)[1:]
                self.assertTrue(jobs)
                for job in jobs:
                    self.assertRegex(job, r'(?m)^    timeout-minutes: \d+$')
