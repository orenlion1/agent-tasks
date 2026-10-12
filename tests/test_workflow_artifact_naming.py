"""Behavior of the independently copied workflow naming runtime."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/workflow-artifact-naming'
SCRIPT = SKILL / 'scripts/resolve_artifact_names.py'


class WorkflowArtifactNamingTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.repo = self.base / 'unrelated'
        self.repo.mkdir()

    def run_helper(self, *args, script=SCRIPT, success=True, cwd=None):
        result = subprocess.run([sys.executable, '-B', str(script), '--repository-root', str(self.repo), *args], text=True, capture_output=True, cwd=cwd)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        return json.loads(result.stdout) if success else result.stderr

    def config(self, locations):
        path = self.repo / 'workflow-artifact-naming.json'
        path.write_text(json.dumps({'schema': 'workflow-artifact-naming/v1', 'locations': locations}, indent=2)+'\n')
        return path

    def test_location_summary_without_task_identity_is_read_only(self):
        config=self.config({'TASK':'approved/tasks','LOG':'../logs','SPEC':'../specs'})
        before=config.read_bytes()
        result=subprocess.run([sys.executable,'-B',str(SCRIPT),'--repository-root',str(self.repo),'--locations'],text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        value=json.loads(result.stdout)
        self.assertEqual(value['TASK']['path'],'approved/tasks')
        self.assertEqual(value['LOG']['path'],'../logs')
        self.assertEqual(value['SPEC']['path'],'../specs')
        self.assertEqual(value['PLAN']['path'],'docs/plans')
        self.assertEqual(config.read_bytes(),before);self.assertFalse((self.repo/'docs').exists())

    def test_default_destinations_without_task_or_epic(self):
        for kind, directory in {'TASK':'docs/tasks', 'SPEC':'docs/specs', 'PLAN':'docs/plans', 'REPORT':'docs/reports', 'LOG':'logs'}.items():
            with self.subTest(kind=kind):
                value = self.run_helper('--title', 'Scheduled Maintenance', '--type', kind)
                self.assertEqual(value['path'], f'{directory}/{kind}-scheduled-maintenance.md')
                self.assertEqual(value['location_source'], 'default')
        self.assertEqual(list(self.repo.iterdir()), [])

    def test_ascii_normalization_and_safe_explicit_identity(self):
        for title, slug in [(' A___B!! C ', 'a-b-c'), ('Caf\u00e9 42', 'caf-42'), ('\u0130 Foo', 'i-foo'), ('\u00c4 \u00df \u4e2d a', 'a')]:
            self.assertEqual(self.run_helper('--title', title, '--type', 'REPORT')['slug'], slug)
        for title in ('!!', '\u4e2d\u6587', ''):
            self.run_helper('--title', title, '--type', 'REPORT', success=False)
        for slug in ('../escape', 'UPPER', 'a--b', 'a/b', 'a-', '-a', ''):
            self.run_helper('--slug', slug, '--type', 'TASK', success=False)

    def test_stable_assets_children_suffixes_and_draft(self):
        self.assertEqual(self.run_helper('--slug','sample','--type','DIAGRAM','--destination','docs/diagrams','--suffix','network','--extension','svg')['path'], 'docs/diagrams/DIAGRAM-sample-network.svg')
        self.assertEqual(self.run_helper('--slug','sample','--type','LOG','--ticket','WFA-1')['path'], 'logs/LOG-sample-WFA-1.md')
        self.assertEqual(self.run_helper('--title','Sample','--type','TASK','--draft')['path'], 'docs/tasks/TASK.md')
        self.assertEqual(self.run_helper('--slug','sample','--type','DIAGRAM','--asset','--suffix','timeline','--extension','svg')['path'], 'logs/assets/sample/DIAGRAM-sample-timeline.svg')
        for flag, value in [('--suffix','../bad'), ('--extension','../txt'), ('--extension','.md'), ('--ticket','a/b')]:
            self.run_helper('--slug','sample','--type','LOG',flag,value,success=False)

    def test_sibling_configuration_inherits_defaults_and_preserves_bytes(self):
        config = self.config({'LOG':'../logs', 'SPEC':'../specs'})
        before = config.read_bytes()
        for _ in range(2):
            for kind, expected in [('LOG','../logs/LOG-sample.md'),('SPEC','../specs/SPEC-sample.md'),('REPORT','docs/reports/REPORT-sample.md')]:
                self.assertEqual(self.run_helper('--slug','sample','--type',kind,cwd=self.base)['path'],expected)
            child=self.run_helper('--slug','sample','--type','LOG','--ticket','WFA-1')
            self.assertEqual(child['path'],'../logs/LOG-sample-WFA-1.md')
            asset=self.run_helper('--slug','sample','--type','DIAGRAM','--asset','--extension','svg')
            self.assertEqual(asset['path'],'../logs/assets/sample/DIAGRAM-sample.svg')
        self.assertEqual(config.read_bytes(),before)
        self.assertFalse((self.base/'logs').exists())
        self.assertFalse((self.base/'specs').exists())

    def test_explicit_destination_beats_configuration_without_edit(self):
        config=self.config({'SPEC':'../specs'})
        before=config.read_bytes()
        value=self.run_helper('--slug','sample','--type','SPEC','--destination','approved/specifications')
        self.assertEqual(value['path'],'approved/specifications/SPEC-sample.md')
        self.assertEqual(value['location_source'],'explicit')
        self.assertEqual(config.read_bytes(),before)

    def test_absolute_destination_and_copied_runtime_are_independent_of_cwd(self):
        copy=self.base/'copied-skill'; shutil.copytree(SKILL,copy)
        self.config({'LOG':'../logs'})
        value=self.run_helper('--title','Sample','--type','LOG',script=copy/'scripts/resolve_artifact_names.py',cwd=self.base)
        self.assertEqual(value['path'],'../logs/LOG-sample.md')
        absolute=self.base/'approved'
        value=self.run_helper('--title','Sample','--type','REPORT','--destination',str(absolute))
        self.assertEqual(value['absolute_path'],str(absolute/'REPORT-sample.md'))
        self.assertEqual(value['output_root'],str(absolute))
        self.assertFalse(absolute.exists())

    def test_malformed_configuration_fails_without_fallback_or_repair(self):
        path=self.repo/'workflow-artifact-naming.json'
        values=['{bad', '{"schema":"unsupported","locations":{}}', '{"schema":"workflow-artifact-naming/v1","locations":{"LOG":null}}', '{"schema":"workflow-artifact-naming/v1","locations":{"OTHER":"x"}}', '{"schema":"workflow-artifact-naming/v1","locations":{"LOG":""}}', '{"schema":"workflow-artifact-naming/v1","locations":{"LOG":"$HOME/logs"}}', '{"schema":"workflow-artifact-naming/v1","locations":{"LOG":"a*"}}', '{"schema":"workflow-artifact-naming/v1","locations":{},"locations":{}}']
        for text in values:
            with self.subTest(text=text):
                path.write_text(text); before=path.read_bytes()
                self.run_helper('--slug','sample','--type','LOG','--destination','explicit',success=False)
                self.assertEqual(path.read_bytes(),before)
        self.assertEqual([p.name for p in self.repo.iterdir()],['workflow-artifact-naming.json'])

    def test_escaping_symlink_refused_and_owned_existing_path_reused(self):
        outside=self.base/'elsewhere';outside.mkdir()
        (self.repo/'logs').symlink_to(outside,target_is_directory=True)
        self.run_helper('--slug','sample','--type','LOG',success=False)
        (self.repo/'logs').unlink(); (self.repo/'logs').mkdir()
        target=self.repo/'logs/LOG-sample.md';target.write_text('owned historical bytes\n')
        first=self.run_helper('--slug','sample','--type','LOG')
        second=self.run_helper('--slug','sample','--type','LOG')
        self.assertEqual(first,second);self.assertEqual(target.read_text(),'owned historical bytes\n')
        target.unlink();target.symlink_to(outside/'LOG-sample.md')
        self.run_helper('--slug','sample','--type','LOG',success=False)

    def test_configured_root_symlink_and_case_collision_refused(self):
        self.config({'LOG':'../logs'})
        elsewhere=self.base/'elsewhere';elsewhere.mkdir()
        (self.base/'logs').symlink_to(elsewhere,target_is_directory=True)
        self.run_helper('--slug','sample','--type','LOG',success=False)
        (self.base/'logs').unlink();(self.base/'logs').mkdir()
        (self.base/'logs/log-SAMPLE.md').write_text('unrelated')
        self.run_helper('--slug','sample','--type','LOG',success=False)

    def test_canonical_filesystem_root_is_not_a_destination(self):
        self.run_helper('--slug','sample','--type','REPORT','--destination','/tmp/..',success=False)
        self.run_helper('--slug','sample','--type','REPORT','--destination','../../../../../../../../../../..',success=False)

    def test_non_directory_parent_and_invalid_path_encoding_are_refused(self):
        (self.repo/'docs').write_text('unrelated file')
        self.run_helper('--slug','sample','--type','REPORT',success=False)
        self.run_helper('--slug','sample','--type','REPORT','--destination','docs/outputs',success=False)

    def test_invalid_unicode_in_any_configuration_entry_is_refused(self):
        # JSON escaping of an unpaired surrogate must produce a controlled refusal.
        (self.repo/'workflow-artifact-naming.json').write_text('{"schema":"workflow-artifact-naming/v1","locations":{"REPORT":"\\ud800"}}')
        self.run_helper('--slug','sample','--type','REPORT',success=False)
        self.run_helper('--slug','sample','--type','TASK','--destination','explicit',success=False)

    def test_invalid_configured_root_cannot_be_masked_by_destination(self):
        self.config({'LOG':'/tmp/..'})
        self.run_helper('--slug','sample','--type','REPORT','--destination','explicit',success=False)

    def test_legacy_normalization_golden_outputs(self):
        # Captured from the pre-extraction resolver on the supported UTF-8 host.
        for title, expected in [('Foo: BAR___42', 'foo-bar-42'), ('İ Foo', 'i-foo'), ('İFoo','ifoo'), ('FİLE','file'), ('iİi','iii'), ('İ99','i99'), ('Café Test', 'caf-test')]:
            result=subprocess.run([sys.executable,'-B',str(SCRIPT),'--normalize-title',title],text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(result.stdout.strip(),expected)

    def test_supporting_types_require_a_selected_directory(self):
        self.run_helper('--slug','sample','--type','ADR',success=False)
        self.run_helper('--slug','sample','--type','../ADR','--destination','docs',success=False)
        self.run_helper('--slug','sample','--type','SPEC','--ticket','WFA-1',success=False)
        self.run_helper('--slug','sample','--type','LOG','--draft',success=False)


if __name__=='__main__': unittest.main()
