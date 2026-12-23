# SPDX-License-Identifier: MIT
"""Shared knowledge and promotion-verdict contract."""
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tarfile

ROLES = {'training', 'validation', 'regression', 'negative'}
CONDITIONS = {'container_version', 'generation', 'native_class', 'schema'}
HEX = re.compile(r'^[0-9a-f]{64}$')
REV = re.compile(r'^[0-9a-f]{40}$')
NAME = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def text(value):
    return isinstance(value, str) and bool(value.strip())


def scalar(value):
    return text(value) or type(value) in (int, bool) or type(value) is float and math.isfinite(value)


def pins(items, *, role=False, relative=False, nonempty=False):
    require(isinstance(items, list) and (items or not nonempty), 'missing pinned files')
    seen = set()
    for item in items:
        require(isinstance(item, dict) and set(item) == ({'path', 'sha256', 'role'} if role else {'path', 'sha256'}), 'invalid pin fields')
        path = item['path']
        require(text(path) and HEX.fullmatch(item['sha256'] or ''), 'invalid path or SHA-256')
        if relative:
            require(not Path(path).is_absolute() and '..' not in Path(path).parts, 'implementation and reader paths must be relative')
        require(path not in seen, 'duplicate pin: ' + path)
        seen.add(path)
        if role:
            require(item['role'] in ROLES, 'invalid evaluation role')


def unresolved(value):
    if isinstance(value, dict):
        return any(unresolved(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return any(unresolved(item) for item in value)
    return isinstance(value, str) and value.strip().lower() in ('unknown', 'unresolved', 'unsupported', '*')


def rule_hashes(implementation, reader_revision):
    """Accepted identities of one implementation list; each covers every listed file hash."""
    compact = dict(sort_keys=True, separators=(',', ':'))
    if len(implementation) == 1:
        return {implementation[0]['sha256']}
    return {sha(json.dumps(implementation, **compact).encode()),
            sha(json.dumps(dict(implementation=implementation, reader_revision=reader_revision), **compact).encode())}


def record(value):
    required = {'schema_version', 'rule_id', 'family', 'statement', 'status', 'fields', 'conditions', 'implementation', 'reader_revision', 'evaluations', 'counterexamples', 'uncertainty', 'write_rule'}
    optional = {'reader_root', 'reader_files', 'dependencies', 'entry_point', 'claimed_repairs'}
    require(isinstance(value, dict) and required <= value.keys() and not value.keys() - required - optional, 'invalid knowledge fields')
    require(type(value['schema_version']) is int and value['schema_version'] == 1, 'unsupported knowledge schema version')
    require(text(value['rule_id']) and NAME.fullmatch(value['rule_id']) and text(value['family']) and text(value['statement']), 'invalid knowledge identity')
    require(value['status'] == 'candidate' and value['write_rule'] is False, 'only read-only candidates may be added')
    require(isinstance(value['fields'], list) and value['fields'], 'missing fields')
    for field in value['fields']:
        require(isinstance(field, dict) and set(field) == {'name', 'type', 'unit', 'encoding'} and all(text(x) for x in field.values()), 'invalid field')
    c = value['conditions']
    require(isinstance(c, dict) and CONDITIONS <= c.keys() and all(text(k) and (scalar(v) or isinstance(v, list) and bool(v) and all(scalar(x) for x in v)) for k, v in c.items()), 'invalid or incomplete conditions')
    pins(value['implementation'], relative=True, nonempty=True)
    pins(value['evaluations'], role=True)
    require(isinstance(value['reader_revision'], str) and REV.fullmatch(value['reader_revision']), 'invalid reader revision')
    require(text(value.get('reader_root')) and Path(value['reader_root']).is_absolute(), 'absolute reader_root required')
    pins(value.get('reader_files'), relative=True, nonempty=True)
    require(isinstance(value['counterexamples'], list) and isinstance(value['uncertainty'], list) and all(text(s) for s in value['uncertainty']), 'invalid uncertainties or counterexamples')
    claims = value.get('claimed_repairs', [])
    require(isinstance(claims, list) and all(isinstance(c, dict) and set(c) == {'source_sha256', 'gap', 'field'} and isinstance(c['source_sha256'], str) and HEX.fullmatch(c['source_sha256']) and text(c['gap']) and text(c['field']) for c in claims), 'invalid claimed repairs')
    deps = value.get('dependencies', [])
    require(isinstance(deps, list), 'invalid dependencies')
    for dep in deps:
        require(isinstance(dep, dict) and set(dep) == {'rule_id', 'knowledge_sha256'} and text(dep['rule_id']) and NAME.fullmatch(dep['rule_id']) and isinstance(dep['knowledge_sha256'], str) and HEX.fullmatch(dep['knowledge_sha256']), 'invalid dependency')
    require(len({d['rule_id'] for d in deps}) == len(deps), 'duplicate dependency')
    entry = value.get('entry_point')
    if entry is not None:
        require(isinstance(entry, dict) and set(entry) == {'path', 'function', 'arguments'} and entry['path'] in {p['path'] for p in value['implementation']} and text(entry['function']) and entry['function'].isidentifier() and not entry['function'].startswith('_') and isinstance(entry['arguments'], list) and entry['arguments'].count('$document') == 1 and all(v is None or scalar(v) for v in entry['arguments']), 'invalid entry point')
    return value


def verdict(value):
    require(isinstance(value, dict) and set(value) == {'schema_version', 'rule_id', 'knowledge_sha256', 'verdict', 'reasons', 'evaluations', 'write_rule', 'evidence_level'}, 'invalid verdict fields')
    require(type(value['schema_version']) is int and value['schema_version'] == 1, 'unsupported verdict schema version')
    require(text(value['rule_id']) and NAME.fullmatch(value['rule_id']) and isinstance(value['knowledge_sha256'], str) and HEX.fullmatch(value['knowledge_sha256']), 'invalid verdict identity')
    require(value['verdict'] in ('validated', 'contradicted', 'held') and value['write_rule'] is False, 'invalid verdict or write authorization')
    require(isinstance(value['reasons'], list) and all(text(s) for s in value['reasons']), 'invalid verdict reasons')
    require(value['evidence_level'] in ('blind', 'disclosed_disjoint', 'none') and ((value['verdict'] == 'validated') == (value['evidence_level'] != 'none')), 'invalid verdict evidence level')
    pins(value['evaluations'], role=True, nonempty=value['verdict'] == 'validated')
    return value




def evaluation(value):
    required = {'schema_version', 'rule_id', 'family', 'rule_sha256', 'implementation', 'reader_revision', 'role', 'lineage', 'rows', 'roster', 'publication', 'native_acceptance'}
    require(isinstance(value, dict) and required <= value.keys(), 'missing evaluation fields')
    require(type(value['schema_version']) is int and value['schema_version'] == 1, 'invalid evaluation version')
    require(text(value['rule_id']) and NAME.fullmatch(value['rule_id']) and text(value['family']) and isinstance(value['rule_sha256'], str) and HEX.fullmatch(value['rule_sha256']), 'invalid evaluation identity')
    pins(value['implementation'], relative=True, nonempty=True)
    require(isinstance(value['reader_revision'], str) and REV.fullmatch(value['reader_revision']), 'invalid evaluation revision')
    require(value['role'] in ROLES and text(value['lineage']), 'invalid evaluation role or lineage')
    require(value['publication'] is False and value['native_acceptance'] == 'not_established', 'invalid evaluation acceptance')
    if 'harness_and_dependencies' in value:
        pins(value['harness_and_dependencies'], relative=True, nonempty=True)
    for name in ('manifest', 'case_metadata_manifest'):
        if name in value:
            pins([value[name]], relative=True, nonempty=True)
    if value['role'] == 'validation':
        require(value.get('validation_evidence') in ('blind', 'disclosed_disjoint'), 'missing or invalid validation evidence level')
    require(isinstance(value['roster'], list) and value['roster'] and all(isinstance(h, str) and HEX.fullmatch(h) for h in value['roster']), 'invalid evaluation roster')
    require(isinstance(value['rows'], list) and value['rows'], 'missing evaluation rows')
    for row in value['rows']:
        keys = {'source_sha256', 'measurement_sha256', 'source_path', 'measurement_path', 'field', 'predicted', 'measured', 'matched', 'reason'}
        require(isinstance(row, dict) and keys <= row.keys(), 'missing evaluation row fields')
        require(isinstance(row['source_sha256'], str) and HEX.fullmatch(row['source_sha256']) and text(row['source_path']) and text(row['field']), 'invalid evaluation row source or field')
        require(row['matched'] is None or type(row['matched']) is bool, 'invalid evaluation row match')
        if row['matched'] is None:
            require(text(row['reason']), 'held row requires a reason')
        else:
            require(isinstance(row['measurement_sha256'], str) and HEX.fullmatch(row['measurement_sha256']) and text(row['measurement_path']), 'missing matched row measurement')
    return value


@lru_cache(maxsize=32)
def small_archive(path, stamp):
    """All members at once, because every separate read of a compressed archive starts from its beginning."""
    with tarfile.open(path, 'r:*') as tar:
        # As in tarfile itself, the last entry of a name decides, even when it is not a usable file.
        entries = [e for e in {e.name: e for e in tar}.values() if e.isfile() and e.size <= 10_000_000]
        if sum(e.size for e in entries) > 50_000_000:
            return None
        return {e.name: tar.extractfile(e).read() for e in entries}


def archive_member(path, stamp, member):
    held = small_archive(path, stamp)
    if held is not None:
        require(member in held, 'missing or invalid archive evidence member')
        return held[member]
    with tarfile.open(path, 'r:*') as tar:
        entry = tar.getmember(member)
        require(entry.isfile() and entry.size <= 10_000_000, 'invalid archive evidence member')
        return tar.extractfile(entry).read()


def pinned_bytes(path, expected, base):
    require(isinstance(expected, str) and HEX.fullmatch(expected), 'invalid SHA-256 pin: ' + str(path))
    name = str(path)
    if name.startswith('tar:'):
        archive, member = name[4:].split('!', 1)
        require(member and not member.startswith('/') and '..' not in Path(member).parts, 'invalid archive member')
        archive_path = Path(archive)
        archive_path = archive_path if archive_path.is_absolute() else base / archive_path
        stat = archive_path.stat()
        raw = archive_member(archive_path, (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns), member)
    else:
        source = Path(path)
        raw = (source if source.is_absolute() else base / source).read_bytes()
    require(sha(raw) == expected, 'changed evidence or implementation hash: ' + name)
    return raw


def reader_check(rule):
    root = Path(rule['reader_root'])
    try:
        revision = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'], text=True, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError('reader checkout unavailable') from exc
    require(revision == rule['reader_revision'], 'reader revision changed')
    require(not dirty, 'reader checkout has changed or untracked files')
    for item in rule['reader_files']:
        path = root / item['path']
        try:
            actual = sha(path.read_bytes())
        except OSError as exc:
            raise ValueError('reader file missing: ' + str(path)) from exc
        require(actual == item['sha256'], 'reader file changed: ' + str(path))
