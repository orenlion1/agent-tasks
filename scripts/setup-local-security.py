#!/usr/bin/env python3
"""Set up the private disclosure preflight."""

import argparse
import getpass
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import warnings

from generate_disclosure_fingerprints import MAX_BYTES, generate_fingerprints, valid_fingerprint, write_fingerprints


ROOT = Path(__file__).resolve().parents[1]


def read_fingerprints(path):
    with path.open('rb') as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('The approved fingerprint file exceeds the supported size.')
    try:
        entries = json.loads(data)
    except (UnicodeError, ValueError):
        raise ValueError('The fingerprint file must contain approved JSON.') from None
    if not isinstance(entries, list) or not entries or not all(valid_fingerprint(entry) for entry in entries):
        raise ValueError('Expected approved fingerprint entries with length, sha256 and optional match mode.')
    return entries


def private_entry():
    print('Enter the exact approved identifiers, one per prompt. Submit a blank entry to finish.', flush=True)
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        try:
            return generate_fingerprints(iter(lambda: getpass.getpass('Approved identifier: '), ''))
        except (EOFError, getpass.GetPassWarning):
            raise ValueError('Private entry requires a terminal that can hide input.') from None


def setup_fingerprints(source, *, from_identifiers=False):
    home = Path.home()
    default_source = home / 'private' / 'fingerprints.json'
    destination = home / '.config' / 'disclosure' / 'private-fingerprints.json'
    if source is None and not from_identifiers and default_source.exists():
        source = default_source
    if destination.resolve() == ROOT or ROOT in destination.resolve().parents:
        raise ValueError('The destination for private fingerprints must be outside this checkout.')
    if destination.is_symlink() or destination.parent.is_symlink():
        raise ValueError('The disclosure directory and fingerprint file must use regular paths.')
    if source:
        source = source.expanduser()
        mode = source.stat().st_mode
        if not stat.S_ISREG(mode) or ROOT in source.resolve().parents:
            raise ValueError('Use an approved regular file outside this checkout.')
        entries = read_fingerprints(source)
    elif from_identifiers:
        entries = private_entry()
    else:
        entries = None
    if entries is not None:
        if not destination.exists():
            write_fingerprints(destination, entries)
        elif not destination.is_file() or read_fingerprints(destination) != entries:
            raise ValueError('The existing local fingerprint file differs. Review it before replacing it.')
    elif not destination.is_file():
        raise ValueError('Place approved JSON at ~/private/fingerprints.json or supply --fingerprints PATH.')
    read_fingerprints(destination)
    if stat.S_IMODE(destination.stat().st_mode) != 0o600:
        raise ValueError('Set the local fingerprint file permissions to 0600, then retry.')
    environment = dict(os.environ, DISCLOSURE_PRIVATE_FINGERPRINTS_FILE=str(destination))
    environment.pop('DISCLOSURE_PRIVATE_FINGERPRINTS', None)
    subprocess.run(['bash', 'scripts/check-disclosure.sh', '--require-private-fingerprints'],
                   cwd=ROOT, env=environment, check=True)
    print('Private disclosure preflight passed.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--fingerprints', type=Path, help='Approved JSON source (default: ~/private/fingerprints.json)')
    source.add_argument('--from-approved-identifiers', action='store_true',
                        help='Generate JSON by entering the complete approved list through hidden terminal prompts')
    args = parser.parse_args()
    try:
        setup_fingerprints(args.fingerprints, from_identifiers=args.from_approved_identifiers)
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        message = str(error) if isinstance(error, ValueError) else 'A prerequisite or checked command failed.'
        print(message, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
