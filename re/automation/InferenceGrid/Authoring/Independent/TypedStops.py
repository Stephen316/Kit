# SPDX-License-Identifier: MIT
"""Replay finished part sources through the pinned typed reader, without changing it."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MANIFEST = ROOT / 're/automation/Corpus.json'
RESERVED = re.compile(r'(single turbo dual overhead cam v8|hiddencanaries|(?:^|[/\\])p05(?:[/\\-]|$)|revol)', re.I)
PINNED = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def digest_file(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''): value.update(chunk)
    return value.hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()


def atomic(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.pending-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(encode(obj)); f.flush(); os.fsync(f.fileno())
        for attempt in range(10):
            try:
                os.replace(name, path)
                break
            except OSError as error:
                if getattr(error, 'winerror', None) not in (32, 33) or attempt == 9:
                    raise
                time.sleep(.05 * (attempt + 1))
    finally:
        if os.path.exists(name): os.unlink(name)


def excluded(path, manifest):
    name = str(path).replace('\\', '/')
    return bool(RESERVED.search(name)) or name.lower() in manifest['paths']


def reservations():
    assets = json.loads(MANIFEST.read_bytes())['assets']
    rows = [x for x in assets if x.get('split') in ('holdout', 'quarantine')]
    return {'paths': {str((ROOT / x['path']).resolve()).replace('\\', '/').lower() for x in rows},
            'hashes': {x['sha256'] for x in rows}}


def local_path(path):
    # Finished runs were recorded by the parent checkout; use only this worktree.
    text = str(path).replace('\\', '/')
    prefix = '/tmp/hoplite/workspace/'
    if Path(text).is_relative_to(ROOT): return Path(text)
    return ROOT / text[len(prefix):] if text.startswith(prefix) else Path(path)


def discover(inputs, reserved):
    sources = {}
    problems = []
    for item in inputs:
        p = Path(item)
        if not p.exists(): raise ValueError('input does not exist: ' + str(p))
        index = p / 'Output/Documents.json'
        if index.is_file():
            raw = index.read_bytes(); run = json.loads(raw)
            if run['state'] == 'running': raise ValueError('run is still running: ' + str(p))
            for name, receipt in sorted(run['documents'].items()):
                source = local_path(name)
                if source.suffix.lower() != '.sldprt' or excluded(name, reserved) or excluded(source, reserved) or excluded(source.resolve(), reserved) or receipt['sha256'] in reserved['hashes']: continue
                info = sources.setdefault(str(source), {'expected': receipt['sha256'], 'docs': []})
                if info['expected'] is not None and info['expected'] != receipt['sha256']: raise ValueError('conflicting source pins')
                info['expected'] = receipt['sha256']
                info['docs'].append({'path': str(p / 'Output' / receipt['directory'] / 'document.json'), 'sha256': receipt['document'], 'revision': receipt['revision']})
            for name in sorted(run['holds']):
                source = local_path(name)
                if source.suffix.lower() == '.sldprt' and not excluded(name, reserved) and not excluded(source, reserved) and not excluded(source.resolve(), reserved):
                    sources.setdefault(str(source), {'expected': None, 'docs': []})
            if index.read_bytes() != raw: raise ValueError('run changed during discovery')
        else:
            for source in ([p] if p.is_file() else p.rglob('*')):
                if source.is_file() and source.suffix.lower() == '.sldprt' and not excluded(source, reserved) and not excluded(source.resolve(), reserved):
                    sources.setdefault(str(source.resolve()), {'expected': None, 'docs': []})
    return sources, problems


def document_info(info, source_hash, revision):
    # The established design signature intentionally merges similar structures.
    sys.path[:0] = [str(HERE), str(ROOT / 'src')]
    from GapRanking import design, housekeeping, rows, signature
    values = []
    for item in info['docs']:
        if item['revision'] != revision: raise ValueError('finished document reader pin differs')
        raw = Path(item['path']).read_bytes()
        if digest(raw) != item['sha256']: raise ValueError('finished document hash changed')
        doc = json.loads(raw)
        if doc['source']['sha256'] != source_hash: raise ValueError('document source mismatch')
        families = sorted({(s.get('attributes') or {}).get('native_type') for s in rows(doc.get('feature_timeline'))
                           if (s.get('attributes') or {}).get('native_type') and not housekeeping(signature(s))})
        values.append((design(doc), families))
    if not values: return None, []
    if any(x != values[0] for x in values): raise ValueError('conflicting finished documents')
    return values[0]


def traceback_details(exc, data):
    from convert.adapters.solidworks.Archive.Bodies.BodyUnsupported import BodyUnsupported
    from convert.adapters.solidworks.Container.Archive import ReadTag
    causes = []
    cur = exc
    while cur is not None and cur not in causes:
        causes.append(cur); cur = cur.__cause__
    frames = []
    for e in causes:
        tb = e.__traceback__
        while tb:
            frames.append(tb.tb_frame); tb = tb.tb_next
    owners, fields, branches, flags = [], [], [], {}
    offset = None
    section_offset = None
    for frame in frames:
        loc = frame.f_locals
        reader = loc.get('ReaderValue') or getattr(loc.get('FrameValue'), 'ReaderValue', None)
        cursor = getattr(reader, 'Cursor', None) or loc.get('Cursor')
        if hasattr(cursor, 'OffsetValue'): offset = cursor.OffsetValue
        section = loc.get('Section')
        if frame.f_code.co_name == 'ReadSectionMut' and hasattr(section, 'OffsetValue'):
            section_offset = section.OffsetValue
        node = loc.get('NodeValue') or getattr(loc.get('FrameValue'), 'NodeValue', None)
        cls = getattr(node, 'ClassValue', None)
        if cls is not None:
            owner = {'class': getattr(cls, 'NameValue', None), 'schema': getattr(cls, 'SchemaValue', None), 'start': getattr(node, 'StartOffset', None), 'index': getattr(node, 'IndexValue', None)}
            if data is not None and owner['start'] is not None:
                try:
                    tag = ReadTag(data, owner['start'])
                    owner['tag_kind'] = tag.kind
                    owner['reference_index'] = tag.index if tag.kind == 'classref' else None
                except (ValueError, IndexError):
                    owner['tag_kind'] = None
                    owner['reference_index'] = None
            if owner not in owners: owners.append(owner)
        context = loc.get('ContextValue') or getattr(loc.get('FrameValue'), 'ContextValue', None)
        if context is not None and hasattr(context, 'FlagsValue'): flags.update(context.FlagsValue)
        rule = loc.get('RuleValue')
        if rule is not None and hasattr(rule, 'KindValue'):
            item = {'kind': rule.KindValue, 'name': rule.NameValue, 'type': rule.TypeValue, 'mode': rule.ModeValue}
            if not fields or item != fields[-1]: fields.append(item)
            if frame.f_code.co_name == 'ReadBranchMut':
                branches.append({**item, 'mask': rule.MaskValue, 'compare': rule.CompareValue, 'expression': repr(rule.ExpressionValue), 'selected': loc.get('Selected')})
    # Only an explicit unsupported body error with a concrete runtime owner is a typed stop.
    unsupported = next((e for e in reversed(causes) if isinstance(e, BodyUnsupported)), None)
    last = owners[-1] if owners else {}
    # Section readers restore the parent cursor during unwinding. Their retained
    # bounded cursor, not the restored outer cursor, owns the failure position.
    if section_offset is not None: offset = section_offset
    return {'status': 'typed_stop' if unsupported is not None and last.get('class') and offset is not None else 'unclassified',
            'exception': type(causes[-1]).__name__, 'message': str(causes[-1])[:500], 'offset': offset,
            'class': last.get('class'), 'schema': last.get('schema'), 'owners': owners,
            'fields': fields, 'branches': branches, 'flags': flags}


def worker(path, expected, reader):
    sys.path.insert(0, str(Path(reader) / 'src'))
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Container.Format import KitResolvedStream
    from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
    from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
    from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
    from convert.adapters.solidworks.Archive.Config.MakeLinkContext import MakeLinkContext
    from convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut import ReadResolvedMut
    raw = Path(path).read_bytes()
    if digest(raw) != expected: return {'status': 'infrastructure', 'reason': 'source changed before replay', 'streams': []}
    result = {'streams': [], 'generation': None, 'container_version': None, 'build': None}
    try:
        archive = SldprtArchive.from_bytes(raw)
        result['generation'] = version = ContainerMo(archive.streams)
        result['container_version'] = archive.format_version
        names = sorted(n for n in archive.streams if re.fullmatch(r'Contents/Config-\d+', n))
        if not names:
            result.update(status='unclassified', reason='no configuration streams'); return result
        def run(name, callback):
            data = None
            try:
                data = archive.require(name)
                value = callback(data)
                result['streams'].append({'stream': name, 'status': 'success', 'end': len(data)})
                return value
            except MemoryError:
                raise
            except Exception as e:
                row = traceback_details(e, data); row['stream'] = name
                result['streams'].append(row); return None
        if version != 19000 or archive.format_version != 4 or KitResolvedStream in archive.streams:
            result.update(status='unclassified', reason='reader supports only ordinary generation 19000 configuration 0')
            for name in names: result['streams'].append({'stream': name, 'status': 'not_attempted', 'reason': result['reason']})
            return result
        manager = run('Contents/CMgr', lambda data: ReadCmgrMut(data, version))
        for name in names:
            if name != 'Contents/Config-0':
                result['streams'].append({'stream': name, 'status': 'not_attempted', 'reason': 'reader only supports configuration 0'}); continue
            headername = name + '-ModelHeader'
            header = run(headername, lambda data: ReadHeaderGraph(data, version))
            config = run(name, lambda data: ReadConfigMut(data, version, header)) if header is not None else None
            if header is None: result['streams'].append({'stream': name, 'status': 'not_attempted', 'reason': 'header did not traverse'})
            resolvedname = name + '-ResolvedFeatures'
            if config is not None and manager is not None:
                def resolved(data):
                    link = MakeLinkContext(config, manager)
                    return ReadResolvedMut(data, version, config.MapValue, link, ReadSource=link['cmgr_f658'] == 1)
                run(resolvedname, resolved)
            else: result['streams'].append({'stream': resolvedname, 'status': 'not_attempted', 'reason': 'configuration or manager did not traverse'})
        result['status'] = 'complete' if all(x['status'] == 'success' for x in result['streams']) else 'held'
        return result
    except MemoryError:
        result.update(status='infrastructure', reason='memory limit')
        return result
    except Exception as e:
        result.update(status='unclassified', reason=type(e).__name__ + ': ' + str(e)[:500]); return result


def knowledge(name):
    # These are pointers to evidence, never evidence that this particular stop has that cause.
    if name == 'moRelation_c': return ['re/solidworks/records/RelationTypedMapGap.md'], 'independently confirm relation variants and manager transitions; assigned to another owner'
    if name == 'moNotesAreaFtrFolder_c': return ['re/solidworks/records/RelationTypedMapGap.md', 're/solidworks/records/VersionedRuns.md'], 'source-derived condition selecting the complete layout'
    if name and name in (ROOT / 're/solidworks/records/Serialize.md').read_text(errors='replace'):
        return ['re/solidworks/records/Serialize.md'], 'correlate this schema and branch with loader witnesses'
    return [], 'identify the exact loader layout, branch condition and field/reference types'


def report(records, held):
    groups, outcomes, stream_outcomes = {}, {}, {}
    for rec in records:
        outcome = rec['result']['status']; outcomes[outcome] = outcomes.get(outcome, 0) + 1
        for row in rec['result'].get('streams', []):
            stream_outcomes[row['status']] = stream_outcomes.get(row['status'], 0) + 1
            if row['status'] != 'typed_stop': continue
            key = encode([row['stream'], row['class'], row['schema'], row['fields'], row['branches'], row['flags'], row['message'], rec['result']['generation'], rec['result']['build'], rec['reader_revision']]).decode().strip()
            g = groups.setdefault(key, {'stream': row['stream'], 'class': row['class'], 'schema': row['schema'], 'fields': row['fields'], 'branches': row['branches'], 'flags': row['flags'], 'message': row['message'], 'generation': rec['result']['generation'], 'build': rec['result']['build'], 'reader_revision': rec['reader_revision'], 'designs': set(), 'families': set(), 'sources': set(), 'unidentified_design_sources': set()})
            g['sources'].add(rec['source_sha256'])
            if rec['design']: g['designs'].add(rec['design'])
            else: g['unidentified_design_sources'].add(rec['source_sha256'])
            g['families'].update(rec['families'])
    rows = []
    for g in groups.values():
        for k in ('designs', 'sources', 'unidentified_design_sources'): g[k] = len(g[k])
        g['families'] = sorted(g['families']); g['knowledge'], g['smallest_missing_fact'] = knowledge(g['class']); rows.append(g)
    rows.sort(key=lambda g: (-g['designs'], -len(g['families']), -g['sources'], str(g['class'])))
    return {'schema_version': 1, 'scope': 'research_only', 'native_acceptance': 'not_established', 'outcomes': outcomes, 'stream_outcomes': stream_outcomes, 'corrupt_records_held': held, 'groups': rows,
            'caveat': 'First typed stop does not prove a feature cause or shared dispatch. Families are document-level co-occurrences, not blocked-feature attribution. Design signatures conservatively merge similar structures.'}


@contextmanager
def ownership(store):
    if sys.platform == 'win32':
        db = sqlite3.connect(store / 'TypedStopsOwner.sqlite3', timeout=0, isolation_level=None)
        try:
            try:
                db.execute('BEGIN EXCLUSIVE')
            except sqlite3.OperationalError as error:
                raise BlockingIOError('another collector owns this store or it is unavailable') from error
            yield
        finally:
            db.close()
    else:
        import fcntl
        with (store / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield


def windows_runner():
    sys.path[:0] = [str(ROOT / 're/automation/EncoderRoundTrip'), str(ROOT / 're/automation')]
    try:
        from DesktopProcess import DesktopProcess
        from WindowsProcess import WindowsProcess
    except (ImportError, OSError) as error:
        raise RuntimeError('Windows memory limit unavailable; install the locked pywin32 development extra') from error
    class LimitedWorker(DesktopProcess):
        hold_members = WindowsProcess.hold_members
        release_members = WindowsProcess.release_members
        finish = WindowsProcess.finish

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.exiting = {}
            self.peak_memory_bytes = 0

    return LimitedWorker


def run_windows(command, timeout, memory_mb, runner):
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            process = runner(command, str(ROOT), stdout=out, stderr=err, commit_limit_bytes=memory_mb * 1024 * 1024)
        except Exception as error:
            raise RuntimeError('Windows memory-limited worker could not be started: ' + str(error)) from error
        try:
            try:
                code = process.wait(timeout)
            except subprocess.TimeoutExpired:
                try:
                    process.kill()
                    process.wait(5)
                    process.finish()
                except Exception as error:
                    raise RuntimeError('Windows worker cleanup failed: ' + str(error)) from error
                raise
            try:
                process.finish()
            except Exception as error:
                raise RuntimeError('Windows worker cleanup failed: ' + str(error)) from error
            out.seek(0)
            return subprocess.CompletedProcess(command, code, out.read().decode('utf-8'), None)
        finally:
            process.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('inputs', nargs='*', help='finished run, folder, or part')
    p.add_argument('--reader', default='/tmp/reader753'); p.add_argument('--revision', default=PINNED); p.add_argument('--store', type=Path)
    p.add_argument('--limit', type=int, default=20); p.add_argument('--timeout', type=float, default=30); p.add_argument('--memory-mb', type=int, default=1024)
    p.add_argument('--worker', action='store_true'); p.add_argument('--source-hash')
    args = p.parse_args()
    if args.worker:
        print(json.dumps(worker(args.inputs[0], args.source_hash, args.reader), separators=(',', ':'))); return
    if not args.store or not args.inputs or args.limit < 0 or args.timeout <= 0 or args.memory_mb <= 0: p.error('provide inputs, --store and nonnegative limit, positive timeout and memory')
    windows = windows_runner() if sys.platform == 'win32' else None
    rev = subprocess.check_output(['git', '-C', args.reader, 'rev-parse', 'HEAD'], text=True).strip()
    if not re.fullmatch('[0-9a-f]{40}', args.revision) or rev != args.revision: raise ValueError('reader revision does not match the requested pin')
    if subprocess.check_output(['git', '-C', args.reader, 'status', '--porcelain', '--untracked-files=all'], text=True).strip(): raise ValueError('reader checkout is dirty')
    rule = digest(b''.join(p.read_bytes() for p in (Path(__file__), MANIFEST, HERE / 'GapRanking.py', ROOT / 're/automation/Records.py', ROOT / 're/automation/ReaderEvidence.py')))
    reserved = reservations(); sources, problems = discover(args.inputs, reserved)
    args.store.mkdir(parents=True, exist_ok=True)
    with ownership(args.store):
        queuefile = args.store / 'queue.json'
        queue = json.loads(queuefile.read_bytes()) if queuefile.exists() else {'next': 0, 'items': {}}
        for path, info in sorted(sources.items()):
            if path not in queue['items']:
                queue['items'][path] = {'order': queue['next']}; queue['next'] += 1
        atomic(queuefile, queue)
        records, held, attempted, reused = [], [], 0, 0
        for path, info in sorted(sources.items(), key=lambda x: queue['items'][x[0]]['order']):
            try:
                source_hash = digest_file(path)
                if source_hash in reserved['hashes']: continue
                if info['expected'] and source_hash != info['expected']: raise ValueError('source hash differs from receipt')
                design, families = document_info(info, source_hash, rev)
                key = digest(encode([source_hash, rev, rule])); recordfile = args.store / 'records' / (key + '.json')
                if recordfile.exists():
                    try:
                        rec = json.loads(recordfile.read_bytes())
                        if rec['cache_key'] != key or rec['source_sha256'] != source_hash or rec['reader_revision'] != rev or rec['rule_sha256'] != rule or rec['record_sha256'] != digest(encode({k:v for k,v in rec.items() if k != 'record_sha256'})): raise ValueError('invalid record integrity')
                        reused += 1
                    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as e:
                        held.append({'source_sha256': source_hash, 'reason': 'damaged record: ' + str(e)}); continue
                elif attempted >= args.limit: continue
                else:
                    attempted += 1
                    def limit_memory():
                        import resource
                        cap = args.memory_mb * 1024 * 1024; resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
                    try:
                        command = [sys.executable, '-B', str(Path(__file__)), '--worker', '--reader', args.reader, '--source-hash', source_hash, path]
                        proc = (run_windows(command, args.timeout, args.memory_mb, windows) if windows else
                                subprocess.run(command, capture_output=True, text=True, timeout=args.timeout, preexec_fn=limit_memory))
                        if proc.returncode:
                            result = {'status': 'infrastructure', 'reason': 'worker exit ' + str(proc.returncode), 'streams': []}
                        else: result = json.loads(proc.stdout)
                    except subprocess.TimeoutExpired: result = {'status': 'infrastructure', 'reason': 'timeout', 'streams': []}
                    except (OSError, json.JSONDecodeError) as e: result = {'status': 'infrastructure', 'reason': type(e).__name__ + ': ' + str(e)[:200], 'streams': []}
                    rec = {'schema_version': 1, 'cache_key': key, 'source_sha256': source_hash, 'reader_revision': rev, 'rule_sha256': rule, 'result': result}
                    rec['record_sha256'] = digest(encode(rec)); atomic(recordfile, rec)
                records.append({**rec, 'design': design, 'families': families})
            except (OSError, ValueError, KeyError, TypeError) as e:
                problems.append({'path': path, 'reason': type(e).__name__ + ': ' + str(e)[:200]})
        summary = report(records, held); summary.update(reader_revision=rev, rule_sha256=rule, discovered=len(sources), attempted=attempted, reused=reused, source_holds=problems)
        atomic(args.store / 'Ranking.json', summary)
        print(json.dumps({'discovered':len(sources), 'attempted':attempted, 'reused':reused, 'source_holds':len(problems), 'damaged_records':len(held), 'outcomes':summary['outcomes'], 'stream_outcomes':summary['stream_outcomes'], 'groups':len(summary['groups'])}, sort_keys=True))


if __name__ == '__main__': main()
