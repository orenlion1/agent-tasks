#!/usr/bin/env python3
"""Managed configuration for independent, local-first documentation publication."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import quote, urlsplit

CONFIG_SCHEMA = 'agent-task-external-docs/v1'


class DocsError(ValueError):
    """A safe diagnostic; never include credentials or provider response bodies."""


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DocsError('duplicate configuration key')
        result[key] = value
    return result


def normalize_remote(value):
    if not isinstance(value, str) or any(ord(c) < 33 for c in value):
        raise DocsError('invalid Git remote')
    if value.startswith('git@') and ':' in value:
        host, path = value[4:].split(':', 1)
    else:
        try:
            parsed = urlsplit(value)
        except ValueError as error:
            raise DocsError('invalid Git remote URL') from error
        if (parsed.scheme not in {'https', 'ssh'} or parsed.query or parsed.fragment
                or parsed.password or (parsed.scheme == 'https' and parsed.username)
                or (parsed.scheme == 'ssh' and parsed.username != 'git')):
            raise DocsError('use a credential-free HTTPS or SSH Git remote')
        try:
            if parsed.port is not None:
                raise DocsError('custom Git remote ports are unsupported')
        except ValueError as error:
            raise DocsError('invalid Git remote port') from error
        host, path = parsed.hostname, parsed.path[1:] if parsed.path.startswith('/') else parsed.path
    if path.endswith('.git'):
        path = path[:-4]
    parts = path.split('/')
    if (not host or not re.fullmatch(r'[A-Za-z0-9.-]+', host)
            or len(parts) != 2 or any(p in {'.', '..', ''} or not re.fullmatch(r'[A-Za-z0-9_.-]+', p) for p in parts)):
        raise DocsError('Git remote must identify one owner and repository')
    return 'https://' + host.lower() + '/' + '/'.join(p.lower() for p in parts)


def literal_path(value):
    if (not isinstance(value, (str, Path)) or not str(value)
            or any(c in str(value) for c in '\\$~*?[]') or any(ord(c) < 32 for c in str(value))):
        raise DocsError('checkout must be a literal absolute path')
    path = Path(value)
    if not path.is_absolute() or '..' in path.parts or path == Path(path.anchor):
        raise DocsError('checkout must be a non-root absolute path without traversal')
    return path


def no_symlinks(path):
    for item in (path, *path.parents):
        if item.is_symlink():
            raise DocsError('symlink in selected path')
        if item != path and item.exists() and not item.is_dir():
            raise DocsError('selected path has a non-directory ancestor')
    if path.parent.is_dir():
        if any(p.name != path.name and p.name.casefold() == path.name.casefold() for p in path.parent.iterdir()):
            raise DocsError('case-folded path collision')


def git(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True)
    if result.returncode:
        raise DocsError('cannot verify selected Git repository')
    return result.stdout.strip()


def repository(root):
    path = literal_path(Path(root).absolute())
    no_symlinks(path)
    if not path.is_dir() or Path(git(path, 'rev-parse', '--show-toplevel')).resolve() != path.resolve():
        raise DocsError('select an existing Git checkout root')
    return path, normalize_remote(git(path, 'remote', 'get-url', 'origin'))


def config_file(path=None):
    return Path(path).absolute() if path is not None else Path.home() / '.config/agent-task/external-docs.json'


def load_config(path):
    no_symlinks(path)
    if not path.exists():
        return {'schema': CONFIG_SCHEMA, 'repositories': {}}
    try:
        if not path.is_file() or path.stat().st_size > 65536:
            raise DocsError('configuration must be a regular file at most 64 KiB')
        data = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise DocsError('cannot read external-docs configuration') from error
    if not isinstance(data, dict) or set(data) != {'schema', 'repositories'} or data['schema'] != CONFIG_SCHEMA or not isinstance(data['repositories'], dict):
        raise DocsError('invalid external-docs configuration schema')
    normalized = {}
    for source, entry in data['repositories'].items():
        source = normalize_remote(source)
        if source in normalized:
            raise DocsError('conflicting source remote aliases')
        if not isinstance(entry, dict) or set(entry) != {'remote', 'checkout'}:
            raise DocsError('mapping requires only remote and checkout')
        normalize_remote(entry['remote'])
        literal_path(entry['checkout'])
        normalized[source] = entry
    return {'schema': CONFIG_SCHEMA, 'repositories': normalized}


def destination(source, source_remote, entry):
    checkout = literal_path(entry['checkout'])
    no_symlinks(checkout)
    if checkout == source or source in checkout.parents or checkout in source.parents:
        raise DocsError('source and documentation checkouts must not overlap')
    target, target_remote = repository(checkout)
    remote = normalize_remote(entry['remote'])
    if target_remote != remote or remote == source_remote:
        raise DocsError('documentation origin mismatch or source/destination identity conflict')
    namespace = source_remote.rsplit('/', 1)[1]
    no_symlinks(target / namespace)
    if (target / namespace).exists() and not (target / namespace).is_dir():
        raise DocsError('publication namespace is not a directory')
    return {'enabled': True, 'source_remote': source_remote, 'remote': remote,
            'checkout': str(target), 'namespace': namespace,
            'publication_root': str(target / namespace)}


def resolve(root, config_path=None):
    data = load_config(config_file(config_path))
    if not data['repositories']:
        return {'enabled': False}
    source, remote = repository(root)
    if remote not in data['repositories']:
        return {'enabled': False}
    return destination(source, remote, data['repositories'][remote])


def clone(remote, checkout):
    result = subprocess.run(['git', 'clone', '--', remote, str(checkout)], capture_output=True, text=True)
    if result.returncode:
        raise DocsError('documentation clone failed; configuration was not changed')


def write_config(path, data, before):
    no_symlinks(path)
    lock = path.with_name(path.name + '.lock')
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise DocsError('configuration update already in progress; settings preserved') from error
    identity = os.fstat(descriptor).st_ino
    temporary = None
    try:
        if (path.read_bytes() if path.exists() else None) != before:
            raise DocsError('configuration changed concurrently; settings preserved')
        fd, temporary = tempfile.mkstemp(prefix='.external-docs-', dir=path.parent)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(data, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        no_symlinks(path)
        if lock.lstat().st_ino != identity or (path.read_bytes() if path.exists() else None) != before:
            raise DocsError('configuration changed concurrently; settings preserved')
        os.replace(temporary, path)
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)
        if lock.exists() and lock.lstat().st_ino == identity:
            lock.unlink()
        os.close(descriptor)


def configure(root, remote, config_path=None, checkout=None):
    source, source_remote = repository(root)
    path = config_file(config_path)
    if path == source or source in path.parents:
        raise DocsError('managed configuration must remain outside the source checkout')
    data = load_config(path)
    before = path.read_bytes() if path.exists() else None
    if re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)?', remote):
        if '/' not in remote and urlsplit(source_remote).hostname != 'github.com':
            raise DocsError('bare repository name requires an unambiguous GitHub source owner')
        owner = source_remote.rsplit('/', 2)[1]
        remote = 'https://github.com/' + (remote if '/' in remote else owner + '/' + remote)
    remote = normalize_remote(remote)
    if urlsplit(remote).hostname != 'github.com':
        raise DocsError('external publication currently supports GitHub destinations')
    selected = literal_path(checkout if checkout is not None else source.parent / remote.rsplit('/', 1)[1])
    no_symlinks(selected)
    if selected == source or source in selected.parents or selected in source.parents or remote == source_remote:
        raise DocsError('source and documentation checkouts must be independent')
    entry = {'remote': remote, 'checkout': str(selected)}
    if not selected.exists():
        selected.parent.mkdir(parents=True, exist_ok=True)
        clone(remote, selected)
    result = destination(source, source_remote, entry)
    if data['repositories'].get(source_remote) == entry:
        if resolve(source, path) != result:
            raise DocsError('configuration changed concurrently; settings preserved')
        return result
    data['repositories'][source_remote] = entry
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    write_config(path, data, before)
    if resolve(source, path) != result:
        raise DocsError('saved configuration read-back mismatch')
    return result


MANIFEST_SCHEMA = 'agent-task-external-docs-manifest/v1'


def relative_file(value):
    if (not isinstance(value, str) or not value or '\\' in value
            or any(ord(c) < 32 for c in value) or Path(value).is_absolute()
            or any(p in {'', '.', '..'} or p.startswith('.') for p in value.split('/'))
            or any(p.lower().startswith('rollout-') for p in value.split('/'))):
        raise DocsError('snapshot paths must be source-relative workflow files without hidden metadata')
    return Path(value)


def file_record(path):
    no_symlinks(path)
    if not path.is_file():
        raise DocsError('snapshot file is missing or not regular')
    data = path.read_bytes()
    mode = '100755' if path.stat().st_mode & 0o111 else '100644'
    return data, mode


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode('ascii') + b'\0' + data).hexdigest()


def task_logs(root, slug, log_directory):
    if slug is None:
        return []
    if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
        raise DocsError('supply a verified task slug')
    directory = root / relative_file(log_directory)
    no_symlinks(directory)
    parents = [p for p in [directory / ('LOG-' + slug + '.md'), directory / ('LOG-' + slug)] if p.exists()]
    if len(parents) != 1:
        raise DocsError('task publication requires exactly one parent log')
    children = [p for p in directory.glob('LOG-' + slug + '-*') if re.fullmatch(r'LOG-' + re.escape(slug) + r'-[A-Z0-9]+(?:-[A-Z0-9]+)*(?:\.md)?', p.name)]
    assets = directory / 'assets' / slug
    no_symlinks(assets)
    selected = parents + children
    if assets.exists():
        for path in assets.rglob('*'):
            if any(p.startswith('.') for p in path.relative_to(assets).parts):
                continue
            if path.is_symlink():
                raise DocsError('symlink in task log assets')
            if path.is_file():
                selected.append(path)
    return [p.relative_to(root).as_posix() for p in selected]


def publication_info(root, config_path):
    source, remote = repository(root)
    info = resolve(source, config_path)
    if not info['enabled']:
        raise DocsError('configure an external docs repository before publication')
    if info['namespace'].startswith('.'):
        raise DocsError('source namespace conflicts with repository metadata')
    return source, info


def prepare_snapshot(root, files, slug=None, config_path=None, log_directory='logs'):
    source, info = publication_info(root, config_path)
    selected = list(files) + task_logs(source, slug, log_directory)
    entries, seen = [], {}
    for name in selected:
        relative = relative_file(name).as_posix()
        folded = relative.casefold()
        if folded in seen:
            if seen[folded] == relative:
                continue
            raise DocsError('case-folded snapshot path collision')
        seen[folded] = relative
        data, mode = file_record(source / relative)
        target = Path(info['publication_root']) / relative
        no_symlinks(target)
        previous, previous_mode = file_record(target) if target.exists() else (None, None)
        entries.append({'path': relative, 'sha256': digest(data), 'blob': git_blob(data), 'mode': mode,
                        'previous_sha256': digest(previous) if previous is not None else None,
                        'previous_mode': previous_mode})
    if not entries:
        raise DocsError('publication snapshot has no files')
    return {'schema': MANIFEST_SCHEMA, 'source_remote': info['source_remote'], 'remote': info['remote'],
            'namespace': info['namespace'], 'slug': slug, 'log_directory': log_directory,
            'files': sorted(entries, key=lambda x: x['path'])}


def validate_manifest(root, manifest, config_path):
    source, info = publication_info(root, config_path)
    if (not isinstance(manifest, dict) or set(manifest) != {'schema', 'source_remote', 'remote', 'namespace', 'slug', 'log_directory', 'files'}
            or manifest['schema'] != MANIFEST_SCHEMA
            or any(manifest[k] != info[k] for k in ['source_remote', 'remote', 'namespace'])
            or not isinstance(manifest['files'], list) or not manifest['files']):
        raise DocsError('snapshot identity or schema mismatch')
    relative_file(manifest['log_directory'])
    paths = set()
    for entry in manifest['files']:
        if not isinstance(entry, dict) or set(entry) != {'path', 'sha256', 'blob', 'mode', 'previous_sha256', 'previous_mode'}:
            raise DocsError('invalid snapshot entry')
        path = relative_file(entry['path']).as_posix()
        if path.casefold() in paths:
            raise DocsError('duplicate snapshot path')
        paths.add(path.casefold())
        for field, length in [('sha256', 64), ('blob', 40)]:
            if not isinstance(entry[field], str) or not re.fullmatch('[0-9a-f]{' + str(length) + '}', entry[field]):
                raise DocsError('invalid snapshot digest')
        if entry['mode'] not in {'100644', '100755'} or entry['previous_mode'] not in {None, '100644', '100755'}:
            raise DocsError('invalid snapshot file mode')
        if entry['previous_sha256'] is not None and (not isinstance(entry['previous_sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', entry['previous_sha256'])):
            raise DocsError('invalid snapshot baseline')
    slug = manifest['slug']
    if slug is not None:
        if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
            raise DocsError('invalid snapshot task slug')
        stem = manifest['log_directory'] + '/LOG-' + slug
        if sum(p in paths for p in [stem.casefold(), (stem + '.md').casefold()]) != 1:
            raise DocsError('snapshot omits its mandatory parent log')
    return source, info


def stage_snapshot(root, manifest, config_path=None, documentation_root=None):
    source, info = validate_manifest(root, manifest, config_path)
    target_root, target_remote = repository(documentation_root or info['checkout'])
    if target_remote != info['remote'] or target_root == source or source in target_root.parents or target_root in source.parents:
        raise DocsError('unexpected documentation worktree')
    paths = {x['path'] for x in manifest['files']}
    if not set(task_logs(source, manifest['slug'], manifest['log_directory'])) <= paths:
        raise DocsError('snapshot omits task logs or assets created before staging')
    pending = []
    for entry in manifest['files']:
        data, mode = file_record(source / entry['path'])
        if digest(data) != entry['sha256'] or git_blob(data) != entry['blob'] or mode != entry['mode']:
            raise DocsError('local snapshot changed; prepare a new reviewed snapshot')
        target = target_root / info['namespace'] / entry['path']
        no_symlinks(target)
        old, old_mode = file_record(target) if target.exists() else (None, None)
        old_hash = digest(old) if old is not None else None
        if (old_hash, old_mode) not in {(entry['sha256'], entry['mode']), (entry['previous_sha256'], entry['previous_mode'])}:
            raise DocsError('documentation changed after snapshot preparation; user bytes preserved')
        pending.append((entry, data, target, old_hash, old_mode))
    # All predictable conflicts are rejected before the first destination write.
    for entry, data, target, old_hash, old_mode in pending:
        if (old_hash, old_mode) == (entry['sha256'], entry['mode']):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        no_symlinks(target)
        current, current_mode = file_record(target) if target.exists() else (None, None)
        if (digest(current) if current is not None else None, current_mode) != (old_hash, old_mode):
            raise DocsError('documentation changed at write boundary; user bytes preserved')
        fd, temporary = tempfile.mkstemp(prefix='.external-docs-', dir=target.parent)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temporary, 0o700 if entry['mode'] == '100755' else 0o600)
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    return {'staged_files': [info['namespace'] + '/' + e['path'] for e in manifest['files']],
            'documentation_root': str(target_root), 'git_index_changed': False}


def gh_json(*args, allow_missing=False):
    result = subprocess.run(['gh', *args], capture_output=True, text=True)
    try:
        data = json.loads(result.stdout)
    except (ValueError, TypeError) as error:
        raise DocsError('GitHub CLI operation did not return verifiable JSON') from error
    if result.returncode:
        if allow_missing and isinstance(data, dict) and data.get('message') in {'Branch not protected', 'Not Found'}:
            return None
        raise DocsError('GitHub operation failed; no delivery success claimed')
    return data


def github_repository(info):
    remote = urlsplit(info['remote'])
    if remote.hostname != 'github.com':
        raise DocsError('hosted publication verification supports GitHub')
    return remote.path.lstrip('/')


def verify_snapshot(root, manifest, revision, config_path=None):
    _, info = validate_manifest(root, manifest, config_path)
    if not isinstance(revision, str) or not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise DocsError('verify an exact hosted revision')
    repo = github_repository(info)
    tree = gh_json('api', f'repos/{repo}/git/trees/{revision}?recursive=1')
    if tree.get('truncated'):
        raise DocsError('hosted tree was truncated; verification incomplete')
    entries = {x['path']: x for x in tree['tree']}
    for item in manifest['files']:
        path = info['namespace'] + '/' + item['path']
        remote = entries.get(path)
        if remote is None or remote.get('type') != 'blob' or remote.get('mode') != item['mode'] or remote.get('sha') != item['blob']:
            raise DocsError('hosted snapshot file is missing, stale or has an unexpected mode')
        content = gh_json('api', f'repos/{repo}/contents/{quote(path, safe="/")}?ref={revision}')
        if content.get('encoding') != 'base64':
            content = gh_json('api', f'repos/{repo}/git/blobs/{item["blob"]}')
        if content.get('encoding') != 'base64':
            raise DocsError('hosted file bytes unavailable; verification incomplete')
        try:
            data = base64.b64decode(content['content'], validate=False)
        except (ValueError, TypeError) as error:
            raise DocsError('hosted file bytes invalid') from error
        if digest(data) != item['sha256']:
            raise DocsError('hosted file bytes differ from the reviewed snapshot')
    return {'verified': True, 'revision': revision, 'remote': info['remote'], 'files': len(manifest['files'])}


def delivery_gate(root, manifest, pull_request, expected_head, config_path=None):
    if not isinstance(expected_head, str) or not re.fullmatch(r'[0-9a-f]{40}', expected_head):
        raise DocsError('gate requires an exact reviewed head SHA')
    if not isinstance(pull_request, int) or isinstance(pull_request, bool) or pull_request < 1:
        raise DocsError('gate requires a positive pull-request number')
    _, info = validate_manifest(root, manifest, config_path)
    repo = github_repository(info)
    pr = gh_json('pr', 'view', str(pull_request), '--repo', repo, '--json',
                 'state,isDraft,headRefOid,baseRefName,mergeStateStatus,mergeable,reviewDecision,url')
    if (pr['state'] != 'OPEN' or pr['isDraft'] or pr['headRefOid'] != expected_head
            or pr['mergeStateStatus'] != 'CLEAN' or pr['mergeable'] != 'MERGEABLE'
            or pr['reviewDecision'] not in {'', None, 'APPROVED'}):
        raise DocsError('PR head, checks, review or merge state is not ready')
    base = gh_json('api', f'repos/{repo}')['default_branch']
    if pr['baseRefName'] != base:
        raise DocsError('documentation PR must target its verified default branch')
    rules = gh_json('api', f'repos/{repo}/rules/branches/{quote(base, safe="")}')
    classic = gh_json('api', f'repos/{repo}/branches/{quote(base, safe="")}/protection', allow_missing=True)
    required = []
    for rule in rules:
        if rule['type'] == 'required_status_checks':
            required.extend(rule['parameters']['required_status_checks'])
        if rule['type'] == 'pull_request' and rule['parameters'].get('required_approving_review_count', 0) and pr['reviewDecision'] != 'APPROVED':
            raise DocsError('independent approving review is required')
    if classic:
        status = classic.get('required_status_checks') or {}
        required.extend({'context': x['context'], 'integration_id': x.get('app_id')} for x in status.get('checks', []))
        required.extend({'context': x} for x in status.get('contexts', []))
        if (classic.get('required_pull_request_reviews') or {}).get('required_approving_review_count', 0) and pr['reviewDecision'] != 'APPROVED':
            raise DocsError('independent approving review is required')
    if not required:
        raise DocsError('documentation base has no required CI; publish the PR and stop')
    runs = gh_json('api', f'repos/{repo}/commits/{expected_head}/check-runs')['check_runs']
    statuses = None
    for check in required:
        candidates = [x for x in runs if x['name'] == check['context'] and x['head_sha'] == expected_head
                      and (check.get('integration_id') is None or x['app']['id'] == check['integration_id'])]
        if candidates:
            latest = max(candidates, key=lambda x: x['id'])
            passed = latest['status'] == 'completed' and latest['conclusion'] == 'success'
        elif check.get('integration_id') is None:
            if statuses is None:
                statuses = gh_json('api', f'repos/{repo}/commits/{expected_head}/status')['statuses']
            candidates = [x for x in statuses if x['context'] == check['context']]
            passed = bool(candidates) and max(candidates, key=lambda x: x['id'])['state'] == 'success'
        else:
            passed = False
        if not passed:
            raise DocsError('required CI is absent or unsuccessful for the expected head')
    pages = gh_json('api', '--paginate', '--slurp', f'repos/{repo}/pulls/{pull_request}/files')
    allowed = {info['namespace'] + '/' + x['path'] for x in manifest['files']}
    if any(x['filename'] not in allowed or x.get('previous_filename', x['filename']) not in allowed
           for page in pages for x in page):
        raise DocsError('documentation PR changes files outside its reviewed manifest')
    verify_snapshot(root, manifest, expected_head, config_path)
    return {'ready': True, 'head': expected_head, 'pull_request': pr['url'], 'base': base,
            'required_checks': sorted({x['context'] for x in required})}


def read_manifest(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique_keys)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise DocsError('cannot read a valid snapshot manifest') from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ['configure', 'resolve', 'prepare', 'stage', 'gate', 'verify']:
        command = commands.add_parser(name)
        command.add_argument('--repository-root', required=True)
        command.add_argument('--config')
        if name == 'configure':
            command.add_argument('--remote', required=True)
            command.add_argument('--checkout')
        if name == 'prepare':
            command.add_argument('--file', action='append', default=[])
            command.add_argument('--slug')
            command.add_argument('--log-directory', default='logs')
        if name in {'stage', 'gate', 'verify'}:
            command.add_argument('--manifest', required=True)
        if name == 'stage':
            command.add_argument('--documentation-root')
        if name == 'gate':
            command.add_argument('--pull-request', required=True, type=int)
            command.add_argument('--expected-head', required=True)
        if name == 'verify':
            command.add_argument('--revision', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'configure':
            result = configure(args.repository_root, args.remote, args.config, args.checkout)
        elif args.command == 'resolve':
            result = resolve(args.repository_root, args.config)
        elif args.command == 'prepare':
            result = prepare_snapshot(args.repository_root, args.file, args.slug, args.config, args.log_directory)
        else:
            manifest = read_manifest(args.manifest)
            if args.command == 'stage':
                result = stage_snapshot(args.repository_root, manifest, args.config, args.documentation_root)
            elif args.command == 'gate':
                result = delivery_gate(args.repository_root, manifest, args.pull_request, args.expected_head, args.config)
            else:
                result = verify_snapshot(args.repository_root, manifest, args.revision, args.config)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (DocsError, OSError) as error:
        print(json.dumps({'error': str(error) if isinstance(error, DocsError) else 'filesystem operation failed'}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
