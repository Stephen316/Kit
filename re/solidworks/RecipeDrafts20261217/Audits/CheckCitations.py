#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that every citation in the drafts and audits names a real file and that its recorded quote stands in it.

A matching quote shows only that the cited words exist, not that the claim drawn from them is right.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
DRAFTS = ROOT.parent / 'Drafts'
LEDGERS = ROOT / 'Citations'
REPO = ROOT.parents[3]
REVISION = '218701b09e38ac8832d59273a0183dc17b3a5c55'
LEGACY = ('evidence-index', 'implementation-audit', 'unresolved-fields')
ELSEWHERE = []
VERDICTS = {'checked', 'corrected', 'removed'}
MENTION = re.compile(r'(?<![\w./-])((?:re|src|Documentation|tools|tests)/[\w./ -]*?\.(?:json|jsonl|md|py|cs|ps1|yml|sql))(?![\w])')


@lru_cache(maxsize=None)
def content(name, revision=REVISION):
    """The cited revision, with white space folded so that a line break inside a quote does not matter."""
    result = subprocess.run(['git', '-C', str(REPO), 'show', f'{revision}:{name}'], capture_output=True)
    return ' '.join(result.stdout.decode('utf-8', 'replace').split()) if result.returncode == 0 else None


@lru_cache(maxsize=None)
def available(revision):
    return subprocess.run(['git', '-C', str(REPO), 'cat-file', '-e', revision + '^{commit}'], capture_output=True).returncode == 0


def holds(name, quote, revision=REVISION):
    text = content(name, revision)
    return text is not None and len(quote) >= 8 and ' '.join(quote.split()) in text


def citations(value, pointer=''):
    """Structured citations and repository paths named in prose, with the place that holds them."""
    if isinstance(value, dict):
        named = value.get('file') if isinstance(value.get('file'), str) else value.get('module')
        if isinstance(named, str):
            yield pointer, named.split('::')[0].split('#')[0]
        for key, item in value.items():
            if key not in ('_meta', 'file', 'module', 'quote'):
                yield from citations(item, pointer + '/' + key.replace('~', '~0').replace('/', '~1'))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from citations(item, pointer + '/' + str(index))
    elif isinstance(value, str):
        for name in dict.fromkeys(MENTION.findall(value)):
            yield pointer, name


def owners():
    """Files whose citations need a ledger, by ledger name."""
    found = {}
    for path in sorted(DRAFTS.glob('*.draft.json')):
        found.setdefault(path.name.removesuffix('.draft.json'), []).append(path)
    for path in sorted((ROOT / 'Families').glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        if not data['_meta'].get('quotes_inline'):
            found.setdefault(path.name.split('.')[0], []).append(path)
    for name in LEGACY:
        found.setdefault('legacy', []).append(ROOT / (name + '.json'))
    return found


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


def ledger(slug, paths):
    errors, count = [], 0
    # A long ledger may be split into parts named slug.part.json.
    parts = [p for p in (LEDGERS / (slug + '.json'), *sorted(LEDGERS.glob(slug + '.*.json'))) if p.is_file()]
    if not parts:
        total = sum(len(list(citations(json.loads(p.read_text(encoding='utf-8'))))) for p in paths)
        return ([f'{slug}: no ledger for {total} citations'] if total else []), 0
    rows = [row for path in dict.fromkeys(parts) for row in json.loads(path.read_text(encoding='utf-8'))['citations']]
    known = {}
    for row in rows:
        if row.get('verdict') not in VERDICTS:
            errors.append(f"{slug}: unknown verdict at {row.get('owner')}{row.get('pointer')}")
            continue
        if row['verdict'] != 'checked' and len(row.get('change', '')) < 20:
            errors.append(f"{slug}: {row['verdict']} without saying what changed at {row['owner']}{row['pointer']}")
        if row['verdict'] == 'removed':
            continue
        count += 1
        known[row['owner'], row['pointer'], row['file']] = row
        # A file of an open pull request is not in this repository's history, so its quote can only be checked where that head was fetched.
        head = row.get('pull_request_head')
        if head is not None and (not re.fullmatch('[0-9a-f]{40}', str(head)) or content(row['file']) is not None):
            errors.append(f"{slug}: {row['file']} exists at the inspected revision or its pull request head is not a full hash")
        elif head is not None and not available(head):
            ELSEWHERE.append(row['file'])
        elif not holds(row['file'], str(row.get('quote', '')), head or REVISION):
            errors.append(f"{slug}: quote not found in {row['file']} for {row['owner']}{row['pointer']}")
    for owner in paths:
        name = owner.relative_to(ROOT.parent).as_posix()
        present = {(name, pointer, file) for pointer, file in citations(json.loads(owner.read_text(encoding='utf-8')))}
        errors += [f'{slug}: no entry for {o}{p} -> {f}' for o, p, f in sorted(present - known.keys())]
        errors += [f'{slug}: entry for a citation that is not there: {o}{p} -> {f}' for o, p, f in sorted(known.keys() - present) if o == name]
    return errors, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--family', help='one family, or legacy for the three top-level audits')
    parser.add_argument('--audit-only', action='store_true', help='skip the ledgers of drafts and older audits')
    parser.add_argument('--list', action='store_true', help='print the citations that need a ledger entry')
    args = parser.parse_args()
    found = owners()
    if args.list:
        print(json.dumps([dict(owner=p.relative_to(ROOT.parent).as_posix(), pointer=q, file=f, exists=content(f) is not None)
                          for slug, paths in found.items() if args.family in (None, slug)
                          for p in paths for q, f in citations(json.loads(p.read_text(encoding='utf-8')))], indent=1))
        return 0
    errors, count = [], 0
    for slug in sorted({p.name.split('.')[0] for p in (ROOT / 'Families').glob('*.json')}):
        if args.family in (None, slug):
            more, n = audit(slug)
            errors, count = errors + more, count + n
    for slug, paths in sorted(found.items()):
        if args.family in (None, slug) and not args.audit_only:
            more, n = ledger(slug, paths)
            errors, count = errors + more, count + n
    print(f'citations={count} errors={len(errors)}' + (f' from_unfetched_pull_requests={len(ELSEWHERE)}' if ELSEWHERE else ''))
    for error in errors:
        print('ERROR:', error)
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
