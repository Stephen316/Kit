#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that every citation of an audit with inline quotes names a real file and that its quote stands in it.

A matching quote shows only that the cited words exist, not that the claim drawn from them is right.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
REVISION = '218701b09e38ac8832d59273a0183dc17b3a5c55'
MENTION = re.compile(r'(?<![\w./-])((?:re|src|Documentation|tools|tests)/[\w./ -]*?\.(?:json|jsonl|md|py|cs|ps1|yml|sql))(?![\w])')


@lru_cache(maxsize=None)
def content(name, revision=REVISION):
    """The cited revision, with white space folded so that a line break inside a quote does not matter."""
    result = subprocess.run(['git', '-C', str(REPO), 'show', f'{revision}:{name}'], capture_output=True)
    return ' '.join(result.stdout.decode('utf-8', 'replace').split()) if result.returncode == 0 else None


def holds(name, quote, revision=REVISION):
    text = content(name, revision)
    return text is not None and len(quote) >= 8 and ' '.join(quote.split()) in text


def audit(slug):
    """An audit with inline quotes carries each quote beside the claim it supports."""
    errors, count = [], 0
    for role in ('evidence', 'implementation', 'unresolved'):
        path = ROOT / 'Families' / f'{slug}.{role}.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        if not data['_meta'].get('quotes_inline'):
            continue

        def visit(value, pointer=''):
            nonlocal count
            if isinstance(value, dict):
                name = value.get('file') if isinstance(value.get('file'), str) else value.get('module')
                if isinstance(name, str):
                    count += 1
                    if not holds(name, str(value.get('quote', ''))):
                        errors.append(f'{path.name}{pointer}: quote not found in {name}')
                for key, item in value.items():
                    if key != '_meta':
                        visit(item, pointer + '/' + key)
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    visit(item, pointer + '/' + str(index))
            elif isinstance(value, str):
                errors.extend(f'{path.name}{pointer}: no such file at the inspected revision: {name}'
                              for name in MENTION.findall(value) if content(name) is None)
        visit(data)
    return errors, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--family', help='check one family only')
    args = parser.parse_args()
    errors, count, families = [], 0, 0
    for slug in sorted({p.name.split('.')[0] for p in (ROOT / 'Families').glob('*.json')}):
        if args.family in (None, slug):
            more, n = audit(slug)
            errors, count, families = errors + more, count + n, families + bool(n)
    if not families:
        parser.error('no audit with inline quotes matches')
    print(f'families={families} citations={count} errors={len(errors)}')
    for error in errors:
        print('ERROR:', error)
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
