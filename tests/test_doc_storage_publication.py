"""Snapshot integrity and independent GitHub delivery gates."""
import base64
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_doc_storage import docs, repository


class PublicationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source = repository(self.root / 'feature', 'https://github.com/example/service')
        self.checkout = repository(self.root / 'delivery-docs', 'https://github.com/example/delivery-docs')
        source, remote, name = docs.source_repository(self.source)
        self.info = dict(docs.storage_info(source, remote, 'https://github.com/example/delivery-docs',
                                           self.checkout), source_name=name)
        self.task = '2026-12-14-example'
        self.prefix = 'service/' + self.task
        self.archive = self.checkout / self.prefix
        self.files = ['docs/tasks/TASK-example.md', 'docs/specs/SPEC-example.md']
        self.logs = ['logs/LOG-example.md', 'logs/LOG-example-TICKET-1.md', 'logs/assets/example/chart.svg']
        for name in self.files + self.logs + ['logs/LOG-unrelated.md']:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('owned data: ' + name + '\n')
        (self.source / '.gitignore').write_text('logs/\n')
        # A private store keeps the visibility check off the network and out of the other cases.
        self.visibility = 'private'
        provider = patch.object(docs, 'gh_json', side_effect=self.repository_metadata)
        provider.start()
        self.addCleanup(provider.stop)

    def repository_metadata(self, *args, **kwargs):
        self.assertEqual(('api', 'repos/example/delivery-docs'), args)
        return {'default_branch': 'main', 'visibility': self.visibility}

    def prepare(self, replace_owned=False):
        return docs.prepare_snapshot(self.source, self.info, self.files, self.task,
                                     slug='example', replace_owned=replace_owned)

    def test_snapshot_includes_ignored_parent_child_logs_and_assets_but_not_unrelated_logs(self):
        manifest = self.prepare()
        self.assertEqual(set(self.files + self.logs), {x['path'] for x in manifest['files']})
        self.assertFalse((self.archive).exists())

    def test_stage_preserves_source_relative_layout_bytes_and_unrelated_files(self):
        manifest = self.prepare()
        unrelated = self.checkout / 'unrelated.md'
        unrelated.write_text('preserve me')
        docs.stage_snapshot(self.source, self.info, manifest)
        for item in manifest['files']:
            self.assertEqual((self.source / item['path']).read_bytes(), (self.archive / item['path']).read_bytes())
        self.assertEqual('preserve me', unrelated.read_text())
        docs.stage_snapshot(self.source, self.info, manifest)

    def test_public_or_unknown_store_stops_before_any_destination_write(self):
        manifest = self.prepare()
        for visibility, message in [('public', 'repository is public'), (None, 'cannot determine')]:
            self.visibility = visibility
            with self.subTest(visibility=visibility), self.assertRaisesRegex(docs.DocsError, message):
                docs.stage_snapshot(self.source, self.info, manifest)
            self.assertFalse(self.archive.exists())

    def test_document_relative_spec_and_log_links_survive_publication_layout(self):
        task = self.source / self.files[0]
        task.write_text('[Spec](../specs/SPEC-example.md)\n[Log](../../logs/LOG-example.md)\n')
        manifest = self.prepare()
        docs.stage_snapshot(self.source, self.info, manifest)
        published = self.archive / self.files[0]
        self.assertEqual(task.read_bytes(), published.read_bytes())
        self.assertTrue((published.parent / '../specs/SPEC-example.md').is_file())
        self.assertTrue((published.parent / '../../logs/LOG-example.md').is_file())

    def test_asset_added_after_the_cutoff_requires_a_new_snapshot(self):
        manifest = self.prepare()
        (self.source / 'logs/assets/example/new-evidence.json').write_text('{}')
        with self.assertRaises(docs.DocsError):
            docs.stage_snapshot(self.source, self.info, manifest)
        self.assertFalse((self.archive).exists())

    def test_source_change_stops_before_any_destination_write(self):
        manifest = self.prepare()
        (self.source / self.logs[0]).write_text('newer local feedback')
        with self.assertRaises(docs.DocsError):
            docs.stage_snapshot(self.source, self.info, manifest)
        self.assertFalse((self.archive).exists())

    def test_removing_a_required_log_from_the_manifest_is_rejected(self):
        manifest = self.prepare()
        manifest['files'] = [x for x in manifest['files'] if x['path'] != self.logs[0]]
        with self.assertRaises(docs.DocsError):
            docs.stage_snapshot(self.source, self.info, manifest)
        self.assertFalse((self.archive).exists())

    def test_destination_change_after_reviewed_baseline_is_preserved(self):
        target = self.archive / self.files[0]
        target.parent.mkdir(parents=True)
        target.write_text('previous owned revision')
        with self.assertRaises(docs.DocsError):
            self.prepare()
        manifest = self.prepare(replace_owned=True)
        target.write_text('concurrent user edit')
        with self.assertRaises(docs.DocsError):
            docs.stage_snapshot(self.source, self.info, manifest)
        self.assertEqual('concurrent user edit', target.read_text())
        self.assertFalse((self.archive / self.logs[0]).exists())

    def test_source_symlinks_traversal_and_hidden_metadata_are_rejected(self):
        link = self.source / 'docs/link.md'
        link.symlink_to(self.source / self.files[0])
        for path in ['docs/link.md', '../outside', '.git/config']:
            with self.subTest(path=path), self.assertRaises(docs.DocsError):
                docs.prepare_snapshot(self.source, self.info, [path], self.task, slug='example')

    def test_case_collisions_are_rejected(self):
        with self.assertRaises(docs.DocsError):
            docs.prepare_snapshot(self.source, self.info, [self.files[0], self.files[0].upper()], self.task)

    def test_publication_to_an_unexpected_checkout_is_rejected(self):
        other = repository(self.root / 'unrelated', 'https://github.com/example/unrelated')
        with self.assertRaises(docs.DocsError):
            docs.storage_info(self.source, self.info['source_remote'], self.info['destination'], other)
        self.assertFalse((other / 'service').exists())

    def remote_fixture(self, manifest):
        head = 'a' * 40
        self.pr = {'state': 'OPEN', 'isDraft': False, 'headRefOid': head, 'baseRefName': 'main', 'mergeStateStatus': 'CLEAN', 'mergeable': 'MERGEABLE', 'reviewDecision': '', 'url': 'https://github.com/example/delivery-docs/pull/1'}
        self.rules = [{'type': 'pull_request', 'parameters': {'required_approving_review_count': 0}}, {'type': 'required_status_checks', 'parameters': {'required_status_checks': [{'context': 'Docs', 'integration_id': 15368}]}}]
        self.check = {'id': 1, 'name': 'Docs', 'head_sha': head, 'status': 'completed', 'conclusion': 'success', 'app': {'id': 15368}}
        self.tree_truncated = False
        self.tree = [{'path': self.prefix + '/' + x['path'], 'sha': x['blob'], 'mode': x['mode'], 'type': 'blob'} for x in manifest['files']]
        self.changed = [{'filename': x['path']} for x in self.tree]
        self.payloads = {x['path']: (self.source / x['path']).read_bytes() for x in manifest['files']}
        def github(*args, **kwargs):
            if args[0] == 'pr':
                return copy.deepcopy(self.pr)
            endpoint = next(x for x in args[1:] if x.startswith('repos/'))
            if endpoint == 'repos/example/delivery-docs':
                return self.repository_metadata('api', endpoint)
            if '/rules/branches/' in endpoint:
                return copy.deepcopy(self.rules)
            if endpoint.endswith('/protection'):
                return None
            if '/check-runs?' in endpoint:
                return [{'check_runs': [copy.deepcopy(self.check)]}]
            if '/pulls/' in endpoint:
                return [copy.deepcopy(self.changed)]
            if '/git/trees/' in endpoint:
                return {'truncated': self.tree_truncated, 'tree': copy.deepcopy(self.tree)}
            if '/contents/' in endpoint:
                name = endpoint.split('/contents/' + self.prefix + '/', 1)[1].split('?', 1)[0]
                data = self.payloads[name]
                return {'type': 'file', 'encoding': 'base64', 'content': base64.b64encode(data).decode()}
            raise AssertionError(endpoint)
        return head, github

    def test_gate_refuses_non_revision_input_before_provider_requests(self):
        manifest = self.prepare()
        def forbidden(*args, **kwargs):
            raise AssertionError('invalid head must not reach provider')
        with patch.object(docs, 'gh_json', side_effect=forbidden), self.assertRaises(docs.DocsError):
            docs.delivery_gate(self.info, manifest, 1, '../unexpected')

    def test_historical_child_log_is_part_of_the_snapshot(self):
        path = self.source / 'logs/LOG-example-TICKET-2'
        path.write_text('historical child evidence')
        self.assertIn(path.relative_to(self.source).as_posix(), {x['path'] for x in self.prepare()['files']})

    def test_published_snapshot_verification_preserves_later_local_edits(self):
        manifest = self.prepare()
        head, github = self.remote_fixture(manifest)
        (self.source / self.logs[0]).write_text('later local feedback')
        with patch.object(docs, 'gh_json', side_effect=github):
            result = docs.verify_snapshot(self.info, manifest, head)
        self.assertTrue(result['verified'])
        self.assertEqual('later local feedback', (self.source / self.logs[0]).read_text())
        with self.assertRaises(docs.DocsError):
            docs.stage_snapshot(self.source, self.info, manifest)

    def test_gate_checks_required_ci_and_exact_hosted_snapshot(self):
        manifest = self.prepare()
        head, github = self.remote_fixture(manifest)
        with patch.object(docs, 'gh_json', side_effect=github):
            result = docs.delivery_gate(self.info, manifest, 1, head)
        self.assertEqual(head, result['head'])
        self.assertTrue(result['ready'])
        self.assertEqual(['Docs'], result['required_checks'])

    def test_host_requires_ci_even_if_upstream_gate_has_no_required_checks(self):
        manifest = self.prepare()
        head, github = self.remote_fixture(manifest)
        self.rules = []
        with patch.object(docs, 'gh_json', side_effect=github):
            receipt = docs.delivery_gate(self.info, manifest, 1, head)
        self.assertFalse(receipt['required_checks'])
        shipping = Path(__file__).resolve().parents[1] / 'plugin/skills/agent-task/references/shipping.md'
        self.assertIn('nonempty `required_checks` list', shipping.read_text())

    def test_gate_rejects_changed_head_missing_controls_failed_ci_and_required_review(self):
        manifest = self.prepare()
        for condition in ['head', 'controls', 'failed', 'app', 'review', 'extra', 'rename']:
            with self.subTest(condition=condition):
                head, github = self.remote_fixture(manifest)
                if condition == 'head': self.pr['headRefOid'] = 'b' * 40
                if condition == 'controls': self.check['name'] = 'Unrelated'
                if condition == 'failed': self.check['conclusion'] = 'failure'
                if condition == 'app': self.check['app']['id'] = 99
                if condition == 'review': self.pr['reviewDecision'] = 'REVIEW_REQUIRED'
                if condition == 'extra': self.changed.append({'filename': 'unrelated.md'})
                if condition == 'rename': self.changed[0]['previous_filename'] = 'unrelated.md'
                with patch.object(docs, 'gh_json', side_effect=github), self.assertRaises(docs.DocsError):
                    docs.delivery_gate(self.info, manifest, 1, head)

    def test_hosted_verification_rejects_missing_stale_symlink_and_truncated_files(self):
        manifest = self.prepare()
        for condition in ['missing', 'bytes', 'mode', 'blob', 'truncated']:
            with self.subTest(condition=condition):
                head, github = self.remote_fixture(manifest)
                if condition == 'missing': self.tree.pop()
                if condition == 'bytes': self.payloads[self.files[0]] = b'stale hosted bytes'
                if condition == 'mode': self.tree[0]['mode'] = '120000'
                if condition == 'blob': self.tree[0]['sha'] = 'b' * 40
                if condition == 'truncated': self.tree_truncated = True
                with patch.object(docs, 'gh_json', side_effect=github), self.assertRaises(docs.DocsError):
                    docs.verify_snapshot(self.info, manifest, head)


if __name__ == '__main__':
    unittest.main()
