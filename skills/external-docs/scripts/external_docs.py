#!/usr/bin/env python3
"""Managed configuration for independent, local-first documentation publication."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlsplit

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ['configure', 'resolve']:
        command = commands.add_parser(name)
        command.add_argument('--repository-root', required=True)
        command.add_argument('--config')
        if name == 'configure':
            command.add_argument('--remote', required=True)
            command.add_argument('--checkout')
    args = parser.parse_args()
    try:
        result = configure(args.repository_root, args.remote, args.config, args.checkout) if args.command == 'configure' else resolve(args.repository_root, args.config)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (DocsError, OSError) as error:
        print(json.dumps({'error': str(error) if isinstance(error, DocsError) else 'filesystem operation failed'}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
