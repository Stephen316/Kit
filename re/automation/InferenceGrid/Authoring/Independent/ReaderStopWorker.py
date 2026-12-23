# SPDX-License-Identifier: MIT
"""Find where the pinned reader stops for one offline gap, without changing the reader or claiming a fix."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
from Records import digest
from GapProgress import atomic, gap_identity, job_directory
from GapRanking import READERS, normalize, rows, signature
from WorkingFiles import CheckedReader, Hash, Run
import TypedStops

SOURCES = 3
PASSING = 2
NAMES = re.compile(r'holdout|hidden|canary|v8|p05|revolve', re.I)
DOCUMENT = {'undecoded_feature', 'retained_record_bytes', 'uninterpreted_code', 'unverified_semantics',
            'undecoded_sketch', 'sketch_operand', 'unowned'}
HELD = set(READERS) | {'typed_scalars', 'scalar_projection', 'archive_generation'}
LIMIT = ('This investigates where the pinned reader stops. It does not change the reader, does not fix or close the gap, '
         'and establishes no native acceptance.')
CURSORS = ('Cursor', 'CursorValue', 'ReaderValue', 'FrameValue', 'Section')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def publish(path, text):
    temporary = path.with_name('.' + path.name + '.' + str(os.getpid()) + '.tmp')
    with temporary.open('w', encoding='utf-8', newline='\n') as target:
        target.write(text)
        target.flush()
        os.fsync(target.fileno())
    try:
        for attempt in range(10):
            try:
                os.replace(temporary, path)
                return
            except OSError as error:
                if getattr(error, 'winerror', None) not in (32, 33) or attempt == 9:
                    raise
                time.sleep(.05 * (attempt + 1))
    finally:
        temporary.unlink(missing_ok=True)


def relative(path):
    path = Path(path)
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.name


# ---- the probe runs in its own process, with the reader imported there only

def chain(exc):
    found = []
    while exc is not None and all(exc is not e for e in found):
        found.append(exc)
        exc = exc.__cause__ if exc.__cause__ is not None else None if exc.__suppress_context__ else exc.__context__
    return found


def frame_row(code, line, reader):
    path = Path(code.co_filename)
    for origin, base in (('reader', reader), ('repository', ROOT)):
        if path.is_relative_to(base):
            return {'origin': origin, 'module': path.relative_to(base).as_posix(), 'function': code.co_qualname, 'line': line}
    return {'origin': 'python', 'module': path.name, 'function': code.co_qualname, 'line': line}


def tb_frames(exc):
    result, tb = [], exc.__traceback__
    while tb is not None:
        result.append((tb.tb_frame, tb.tb_lineno))
        tb = tb.tb_next
    return result


def cursor_of(frame):
    for name in CURSORS:
        value = frame.f_locals.get(name)
        for item in (value, getattr(value, 'Cursor', None), getattr(getattr(value, 'ReaderValue', None), 'Cursor', None)):
            for data, offset in (('BytesValue', 'OffsetValue'), ('BlobValue', 'Offset')):
                buffer, position = getattr(item, data, None), getattr(item, offset, None)
                if isinstance(buffer, (bytes, bytearray, memoryview)) and type(position) is int:
                    return bytes(buffer), position, name
    return None


def shown(value):
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value if len(value) <= 60 else 'text[' + str(len(value)) + ']'
    if isinstance(value, (bytes, bytearray, memoryview, list, tuple, dict, set, frozenset)):
        return type(value).__name__ + '[' + str(len(value)) + ']'
    name = getattr(getattr(value, 'ClassValue', None), 'NameValue', None)
    return 'record ' + str(name) if isinstance(name, str) else type(value).__name__


def snapshot(frame):
    return {k: shown(v) for k, v in sorted(frame.f_locals.items())[:24] if not k.startswith('__')} if frame is not None else {}


def stream_of(buffer, streams):
    equal = [name for name, data in streams.items() if data == buffer]
    if len(equal) == 1:
        return equal[0], 0
    found = []
    for name, data in streams.items():
        start = data.find(buffer)
        if start >= 0:
            found.append((name, start, data.find(buffer, start + 1)))
    if len(found) == 1 and found[0][2] < 0:
        return found[0][0], found[0][1]
    return None, None


def describe(exc, reader, streams, how):
    causes = chain(exc)
    root = causes[-1]
    frames = [(frame, frame_row(frame.f_code, line, reader)) for e in reversed(causes) for frame, line in tb_frames(e)]
    objects = tb_frames(root)
    own = [frame_row(f.f_code, line, reader) for f, line in objects]
    inner = next((f for f, row in reversed(frames) if row['origin'] == 'reader'), None)
    readers = [row for _, row in frames if row['origin'] == 'reader']
    stop = {'how': how, 'exception': type(exc).__name__, 'message': str(exc)[:500],
            'cause': {'exception': type(root).__name__, 'message': str(root)[:500]} if root is not exc else None,
            'reader_frame': next((r for r in reversed(own) if r['origin'] == 'reader'), readers[-1] if readers else None),
            'raising_frame': own[-1] if own else (frames[-1][1] if frames else None),
            'reader_stack': [r['module'] + ':' + r['function'] + ':' + str(r['line']) for r in readers[-6:]]}
    try:
        typed = TypedStops.traceback_details(exc, None)
    except (ImportError, AttributeError, TypeError, ValueError):
        typed = {}
    cursor = next((c + (row,) for frame, row in reversed(frames) if row['origin'] != 'python' and (c := cursor_of(frame))), None)
    position = {'stream': 'unresolved', 'offset': 'unresolved', 'stream_offset': 'unresolved', 'record_start': 'unresolved',
                'record_class': typed.get('class'), 'record_schema': typed.get('schema'), 'exposed_by': None}
    owners = typed.get('owners') or []
    if owners and owners[-1].get('start') is not None:
        position['record_start'] = owners[-1]['start']
    if cursor is not None:
        buffer, offset, name, row = cursor
        stream, base = stream_of(buffer, streams) if streams else (None, None)
        position.update(offset=offset, exposed_by=f"{name} in {row['module']}:{row['function']}")
        if stream is not None:
            position.update(stream=stream, stream_offset=base + offset)
    elif typed.get('offset') is not None:
        position.update(offset=typed['offset'], exposed_by='typed reader frame')
    stop['position'] = position
    stop['values'] = {'raising': snapshot(objects[-1][0] if objects else None),
                      'reader': snapshot(inner) if inner is not None and (not objects or inner is not objects[-1][0]) else {}}
    stop['fields'] = typed.get('fields') or []
    stop['branches'] = typed.get('branches') or []
    return stop


def texts(exc):
    try:
        text = str(exc)
    except Exception:
        return set()
    kind = type(exc)
    return {normalize(text[:240]), normalize(text), normalize(kind.__name__ + ': ' + text),
            normalize(kind.__module__ + '.' + kind.__qualname__ + ': ' + text)}


def builder(start, reader):
    rows_ = []
    frame = start
    while frame is not None:
        row = frame_row(frame.f_code, frame.f_lineno, reader)
        if row['origin'] == 'reader':
            rows_.append(row)
        frame = frame.f_back
    preferred = [r for r in rows_ if not r['module'].startswith('src/interchange/')]
    return (preferred or rows_ or [None])[0]


def traced(classes, codes, reader, sites, diagnostics):
    import interchange
    from interchange.serialization.TypeRegistry import KTypeRegistry
    from interchange.Records.RecordDiagnostic import Diagnostic
    held = []
    def wrap(cls, after):
        original = cls.__init__
        def init(self, *args, **kwargs):
            original(self, *args, **kwargs)
            after(self, sys._getframe(1))
        cls.__init__ = init
        held.append((cls, original))
    for wire, field in sorted(classes.items()):
        cls = KTypeRegistry.get(wire) or getattr(interchange, wire, None)
        if not isinstance(cls, type):
            sites[wire] = {'status': 'unresolved', 'reason': 'type is not registered by the reader'}
            continue
        counts = sites.setdefault(wire, {'status': 'traced', 'field': field, 'sites': {}})['sites']
        def after(self, frame, counts=counts, field=field):
            key = json.dumps(builder(frame, reader), sort_keys=True)
            row = counts.setdefault(key, [0, 0])
            row[0] += 1
            row[1] += bool(field) and getattr(self, field, None) is None
        try:
            wrap(cls, after)
        except (AttributeError, TypeError) as error:
            sites[wire] = {'status': 'unresolved', 'reason': 'construction could not be traced: ' + str(error)[:120]}
    if codes:
        def noted(self, frame):
            if getattr(self, 'code', None) in codes:
                row = {'code': self.code, 'message': str(getattr(self, 'message', ''))[:240], 'builder': builder(frame, reader)}
                if row not in diagnostics:
                    diagnostics.append(row)
        try:
            wrap(Diagnostic, noted)
        except (AttributeError, TypeError):
            diagnostics.append({'code': None, 'message': 'diagnostic construction could not be traced', 'builder': None})
    return held


def neutral(source, expected, reader, targets, streams):
    import WorkingFiles
    reasons = set(targets['reasons'])
    stops, kept, sites, diagnostics, returns = [], [], {}, [], {}
    watch = {(str((reader if origin == 'reader' else ROOT) / module), function): module + ':' + function
             for origin, module, function in targets.get('watch', [])}
    monitoring = sys.monitoring
    tool = 4
    def handled(code, offset, exc):
        if reasons and not any(exc is k for k in kept) and texts(exc) & reasons:
            kept.append(exc)
            stops.append(describe(exc, reader, streams, 'handled'))
    def returned(code, offset, value):
        key = watch.get((code.co_filename, code.co_qualname))
        if key is None:
            return monitoring.DISABLE
        seen = returns.setdefault(key, [])
        if len(seen) < 3:
            seen.append(snapshot(sys._getframe(1)))
    held = traced(dict(targets['classes']), set(targets['codes']), reader, sites, diagnostics)
    monitoring.use_tool_id(tool, 'ReaderStopWorker')
    monitoring.register_callback(tool, monitoring.events.EXCEPTION_HANDLED, handled)
    monitoring.register_callback(tool, monitoring.events.PY_RETURN, returned)
    monitoring.set_events(tool, monitoring.events.EXCEPTION_HANDLED | (monitoring.events.PY_RETURN if watch else 0))
    escaped = None
    scratch = Path(targets['scratch'])
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            WorkingFiles.ReadOne(source, source.parent, scratch, True, expected, True)
    except Exception as error:
        escaped = describe(error, reader, streams, 'escaped')
    finally:
        monitoring.set_events(tool, 0)
        monitoring.free_tool_id(tool)
        for cls, original in held:
            cls.__init__ = original
        scratch.unlink(missing_ok=True)
    constructions = {}
    for wire, value in sorted(sites.items()):
        if value['status'] != 'traced':
            constructions[wire] = value
            continue
        listed = sorted(({'builder': json.loads(k), 'built': n, 'field_unset': m} for k, (n, m) in value['sites'].items()),
                        key=lambda r: (-r['built'], json.dumps(r['builder'], sort_keys=True)))
        constructions[wire] = {'status': 'traced', 'field': value['field'], 'sites': listed}
    return {'stops': stops, 'escaped': escaped, 'diagnostics': diagnostics, 'constructions': constructions,
            'returns': {k: returns[k] for k in sorted(returns)}}


def probe(request):
    reader = Path(request['reader']).resolve(strict=True)
    source, expected = Path(request['source']), request['sha256']
    sys.path.insert(0, str(reader / 'src'))
    original = TypedStops.traceback_details
    def details(exc, data):
        row = original(exc, data)
        frames = [frame_row(f.f_code, line, reader) for f, line in tb_frames(chain(exc)[-1])]
        row['reader_frame'] = next((r for r in reversed(frames) if r['origin'] == 'reader'), None)
        return row
    TypedStops.traceback_details = details
    typed = TypedStops.worker(str(source), expected, str(reader))
    TypedStops.traceback_details = original
    result = {'typed': typed}
    if request['targets']['neutral']:
        from convert.adapters.solidworks.Container.Container import SldprtArchive
        raw = source.read_bytes()
        require(Hash(source) == expected, 'source changed before probing')
        try:
            archive = SldprtArchive.from_bytes(raw)
            streams = {name: archive.require(name) for name in sorted(archive.streams)}
        except Exception:
            streams = {}
        result['neutral'] = neutral(source, expected, reader, request['targets'], streams)
    return result


# ---- the investigation, in the worker process

def kind_of(row, entry):
    stage = row['stage']
    if row['reason'].endswith('absent without a reader finding'):
        return 'absent_without_finding'
    if stage in ('strict_read', 'part_read'):
        return 'strict_read_failure'
    if stage in HELD or stage.startswith('relationship_'):
        return 'held_reader_exception'
    if stage in DOCUMENT:
        return 'unresolved_document_value'
    if stage == 'missing_name_record' or any(f['code'] == stage for f in (entry or {}).get('findings', [])):
        return 'reader_finding'
    return 'unclassified'


def pointer(document, path):
    value = document
    for part in path.split(' -> ')[0].strip('/').split('/'):
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return None, False
    return value, True


def summary(value):
    if isinstance(value, dict):
        data = value.get('object_data') or {}
        return {k: v for k, v in (('type', value.get('$type')), ('native_class', data.get('native_class') if isinstance(data, dict) else None),
                                  ('value', value.get('value') if isinstance(value.get('value'), (str, int, float, bool)) else None)) if v is not None}
    return {'value': value if isinstance(value, (int, float, bool)) or value is None else str(value)[:120]}


def located(document, path, kind):
    """Name the reader type and field that hold this document path."""
    if '#' in path or not path.startswith('/'):
        return None
    target, found = pointer(document, path)
    if not found:
        return None
    if kind == 'absent_without_finding' or not isinstance(target, dict) or '$type' not in target:
        parent, _ = pointer(document, path.split(' -> ')[0].rsplit('/', 1)[0])
        if isinstance(parent, dict) and '$type' in parent:
            return parent['$type'], path.split(' -> ')[0].rsplit('/', 1)[1], summary(target)
        return None
    return target['$type'], None, summary(target)


def tracked(paths):
    names = [p.relative_to(ROOT).as_posix() for p in paths if p.is_relative_to(ROOT)]
    if not names:
        return set()
    listed = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z', '--', *names], capture_output=True, check=True).stdout
    return {ROOT / name for name in listed.decode('utf-8').split('\0') if name}


def locate(recorded):
    parts = [p for p in re.split(r'[\\/]', str(recorded)) if p]
    if Path(recorded).is_absolute() and Path(recorded).is_relative_to(ROOT):
        return Path(recorded)
    for index in range(len(parts)):
        candidate = ROOT.joinpath(*parts[index:])
        if candidate.is_file():
            return candidate
    return None


def exposure(store, pins):
    """Sources the exposure store holds for validation. Writable, so a killed writer's journal is rolled back."""
    if store is None or not pins:
        return {}
    db = sqlite3.connect(Path(store).resolve(strict=True).as_uri() + '?mode=rw', uri=True, timeout=30)
    try:
        require(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='exposure'").fetchone(), 'exposure store has no exposure table')
        tokens = {'archive:' + pin: pin for pin in pins}
        found = db.execute('SELECT token, owner FROM exposure WHERE token IN (' + ','.join('?' * len(tokens)) + ") AND owner<>'training'",
                           sorted(tokens)).fetchall()
        return {tokens[token]: owner for token, owner in sorted(found)}
    finally:
        db.close()


class Gate:
    """Refuse reserved, changed or untracked sources, by name before any byte is read."""
    def __init__(self, store):
        self.reserved = TypedStops.reservations()
        self.store = store

    def check(self, candidates, usable=None, want=None):
        accepted, refused = [], []
        paths = [p for _, p in candidates if p is not None and not NAMES.search(str(p))]
        known = tracked(paths)
        held = exposure(self.store, [pin for pin, _ in candidates])
        for pin, path in candidates:
            if want is not None and len(accepted) >= want:
                break
            reason = None
            if usable is not None and pin not in usable:
                reason = 'reserved split in the ranking; not a usable source'
            elif path is None:
                reason = 'no tracked copy of this source in the repository'
            elif NAMES.search(str(path)) or NAMES.search(str(path.resolve())):
                reason = 'path names a reserved set'
            elif TypedStops.excluded(path, self.reserved) or TypedStops.excluded(path.resolve(), self.reserved) or pin in self.reserved['hashes']:
                reason = 'corpus marks it holdout or quarantine'
            elif pin in held:
                reason = 'exposure store reserves it for ' + held[pin]
            elif path.is_symlink() or path not in known:
                reason = 'not tracked in this repository'
            elif Hash(path) != pin:
                reason = 'source bytes differ from the recorded hash'
            (refused if reason else accepted).append((pin, path, reason))
        return [(pin, path) for pin, path, _ in accepted], [{'sha256': pin, 'reason': reason} for pin, _, reason in refused]


def run_probe(source, pin, reader, targets, folder):
    request = {'source': str(source), 'sha256': pin, 'reader': str(reader), 'targets': dict(targets, scratch=str(folder / (pin[:16] + '.tmp')))}
    process = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), '--probe'], input=json.dumps(request).encode(),
                             cwd=reader, capture_output=True, timeout=900)
    require(process.returncode == 0, 'probe failed for ' + pin[:16] + ': ' + process.stderr.decode('utf-8', 'replace')[-600:])
    result = json.loads(process.stdout)
    path = folder / (pin[:16] + '.json')
    atomic(path, result)
    return result


def matches(row, criteria):
    if 'gap' in criteria:
        return all(row.get(k) == criteria.get(k) for k in ('stage', 'reason', 'owner', 'field'))
    return ((not criteria.get('reason') or criteria['reason'].lower() in row['reason'].lower())
            and (not criteria.get('stage') or criteria['stage'] == row['stage']))


def occurrence(row, kind, pin, entry, document, result):
    found = row['sources'][pin]
    item = {'sha256': pin, 'features': found['features'], 'evidence': found['evidence'], 'kind': kind}
    neutral = result.get('neutral') or {}
    typed = {s.get('message'): s for s in result['typed'].get('streams', []) if s.get('status') in ('typed_stop', 'unclassified')}
    if kind in ('held_reader_exception', 'strict_read_failure', 'reader_finding', 'unclassified'):
        stops = [s for s in neutral.get('stops', []) + [neutral.get('escaped')] if s and (
            {normalize(s['message'][:240]), normalize(s['message']), normalize(s['exception'] + ': ' + s['message'])} & {row['reason']})]
        if stops:
            stop = dict(stops[0])
            root = (stop['cause'] or stop)['message']
            if root in typed and stop['position']['stream'] == 'unresolved':
                hit = typed[root]
                owners = hit.get('owners') or []
                stop['position'] = dict(stop['position'], stream=hit['stream'], offset=hit['offset'], stream_offset=hit['offset'],
                                        record_start=owners[-1]['start'] if owners and owners[-1].get('start') is not None else 'unresolved',
                                        record_class=hit.get('class'), record_schema=hit.get('schema'), exposed_by='typed stream replay')
            item['stop'] = stop
        elif kind != 'reader_finding':
            item['stop'] = {'how': 'not_reproduced', 'reason': 'no exception with this message was observed in the strict re-read'}
    if kind == 'reader_finding':
        code = 'sldprt.native_record_unresolved' if row['stage'] == 'missing_name_record' else row['stage']
        emitted = [d for d in neutral.get('diagnostics', []) if d['code'] == code and (
            row['stage'] == 'missing_name_record' or normalize(d['message']) == row['reason'])]
        item['finding'] = {'code': code, 'emitted_by': emitted[0]['builder'] if emitted else 'unresolved'}
    if kind in ('absent_without_finding', 'unresolved_document_value'):
        places = []
        for path in found['evidence']:
            where = located(document, path, kind) if document else None
            if where is None:
                places.append({'path': path, 'built_by': 'unresolved'})
                continue
            wire, field, value = where
            traced = (neutral.get('constructions') or {}).get(wire) or {}
            sites = [s for s in traced.get('sites', []) if (s['field_unset'] if field and kind == 'absent_without_finding' else s['built'])]
            places.append({'path': path.split(' -> ')[0], 'type': wire, 'field': field, 'value': value,
                           'built_by': sites[0]['builder'] if len(sites) == 1 else 'unresolved' if not sites else 'several',
                           'construction_sites': sites[:4]})
        item['document'] = places
    return item


def stop_signature(item):
    stop, finding = item.get('stop') or {}, item.get('finding') or {}
    position = stop.get('position') or {}
    frame = lambda f: [f['module'], f['function'], f['line']] if isinstance(f, dict) else f
    places = [[re.sub(r'\d+', '#', p['path']), p.get('type'), p.get('field'), frame(p['built_by'])] for p in item.get('document', [])]
    return digest({'kind': item['kind'], 'exception': stop.get('exception'), 'message': normalize(stop.get('message', '')),
                   'cause': (stop.get('cause') or {}).get('exception'), 'reader': frame(stop.get('reader_frame')),
                   'raised': frame(stop.get('raising_frame')), 'stream': position.get('stream'), 'class': position.get('record_class'),
                   'schema': position.get('record_schema'), 'finding': [finding.get('code'), frame(finding.get('emitted_by'))],
                   'places': sorted(places, key=json.dumps)})


def facts(pin, document, result, row, stops=()):
    """Observable properties of one part, keyed by aspect, for comparison only."""
    typed = result['typed']
    values = {'archive generation': typed.get('generation'), 'container version': typed.get('container_version')}
    for stream in typed.get('streams', []):
        values['stream ' + stream['stream']] = stream['status'] + (' ' + str(stream.get('class')) + ' schema ' + str(stream.get('schema'))
                                                                    if stream.get('class') else '')
    # The field the gap names would only restate the gap.
    own = {'definition ' + str(row.get('field'))} | {'definition ' + e.split(' -> ')[0].rsplit('/', 1)[-1]
                                                     for found in row['sources'].values() for e in found['evidence'] if '/definition/' in e}
    if row['owner'] and document:
        for step in rows(document.get('feature_timeline')):
            if signature(step) != row['owner'] or (row['sources'].get(pin) and step['id'] not in row['sources'][pin]['features']):
                continue
            for key, value in sorted({**(step.get('attributes') or {}), **{'definition ' + k: v for k, v in (step.get('definition') or {}).items()}}.items()):
                if key.startswith('native_object_id') or key in own or key in ('name', 'definition $type', 'definition object_data'):
                    continue
                shown = 'absent' if value is None else value if isinstance(value, (int, float, bool, str)) and len(str(value)) <= 60 else 'present'
                values.setdefault('feature ' + key, set()).add(json.dumps(shown))
    for stop in stops:
        for role in ('raising', 'reader'):
            frame = stop.get(role + '_frame')
            for name, value in (stop.get('values') or {}).get(role, {}).items() if isinstance(frame, dict) else ():
                values.setdefault(f"local {frame['module']}:{frame['function']} {name}", set()).add(json.dumps(value))
    for key, seen in ((result.get('neutral') or {}).get('returns') or {}).items():
        for snap in seen:
            for name, value in snap.items():
                values.setdefault(f'local {key} {name}', set()).add(json.dumps(value))
    return values


def observations(failing, passing):
    aspects = {}
    for side, parts in (('failing', failing), ('passing', passing)):
        for values in parts:
            for key, value in values.items():
                if value is None or value == []:
                    continue
                items = value if isinstance(value, (set, list)) else [json.dumps(value)]
                aspects.setdefault(key, {'failing': set(), 'passing': set()})[side].update(str(v) for v in items)
    result = []
    for key, sides in sorted(aspects.items()):
        if sides['failing'] and sides['passing'] and sides['failing'] != sides['passing']:
            result.append({'aspect': key, 'stopping_parts': sorted(sides['failing']), 'passing_parts': sorted(sides['passing']),
                           'separates': not sides['failing'] & sides['passing']})
    order = ('stream', 'local', 'feature', 'archive', 'container', '')
    result.sort(key=lambda r: (not r['separates'], next(i for i, w in enumerate(order) if r['aspect'].startswith(w)), r['aspect']))
    return result[:25]


def hypothesis(groups, observed, failing, passing):
    lead = groups[0] if groups else None
    stop = (lead or {}).get('example', {}).get('stop') or {}
    message = (stop.get('cause') or stop).get('message', '')
    # A measurement that differs between a few parts is expected, so it is not offered as a cause.
    separating = [o for o in observed if o['separates'] and not any(re.fullmatch(r'-?\d+\.\d+', v) for v in o['stopping_parts'] + o['passing_parts'])]
    evidence = []
    if lead:
        evidence.append(f"{lead['sources']} of {failing} re-read sources stop the same way")
    if separating:
        o = separating[0]
        evidence.append(f"{o['aspect']}: stopping parts {', '.join(o['stopping_parts'])}; passing parts {', '.join(o['passing_parts'])}")
    if message.startswith('unsupported SOLIDWORKS'):
        statement = 'The typed reader has no layout or branch that reads this record: ' + message
    elif separating:
        statement = f"The stop may depend on {separating[0]['aspect']}, which differs between the stopping and the passing parts compared."
    elif lead and lead['kind'] == 'absent_without_finding':
        statement = 'The reader leaves this value unset without recording why; the function that builds it is the place to look.'
    else:
        return {'status': 'none', 'statement': 'No observed difference separates the stopping parts from the passing parts compared.',
                'evidence': evidence, 'proven': False}
    return {'status': 'hypothesis', 'statement': statement, 'evidence': evidence, 'proven': False,
            'sample': {'stopping_sources': failing, 'passing_parts': passing}}


def frame_text(frame):
    return f"{frame['module']} {frame['function']}() line {frame['line']}" if isinstance(frame, dict) else str(frame)


def next_steps(groups, observed, command):
    steps = []
    for group in groups[:3]:
        item = group['example']
        stop, finding = item.get('stop') or {}, item.get('finding')
        if stop.get('reader_frame'):
            where = stop['position']
            steps.append(f"Read {frame_text(stop['reader_frame'])} in the pinned reader for the branch that raised {stop['exception']}; "
                         f"the stop is at stream {where['stream']} offset {where['stream_offset']} (record start {where['record_start']}).")
        elif stop.get('raising_frame'):
            steps.append(f"The stop is raised by {frame_text(stop['raising_frame'])}, outside the reader; check what that research code expects from the read.")
        if finding:
            steps.append(f"Find why {frame_text(finding['emitted_by'])} records {finding['code']} for these parts.")
        for place in item.get('document', [])[:1]:
            steps.append(f"Trace {place['path']} ({place.get('type')}{'.' + place['field'] if place.get('field') else ''}) to "
                         f"{frame_text(place['built_by'])} and the source record it reads.")
    if any(o['separates'] for o in observed):
        steps.append('Check the separating observation on more parts before treating it as a condition.')
    steps.append('Reproduce with: ' + command)
    steps.append('Any reader change needs its own gated replay; this report closes nothing.')
    return steps


def investigate(output, reader, revision, criteria, sources, refused, nominated, limit_note, command):
    folder = output / 'Read'
    folder.mkdir()
    probes = output / 'Probes'
    probes.mkdir()
    paths = [p for _, p in sources] + [p for _, p in nominated]
    with contextlib.redirect_stdout(sys.stderr):
        report = Run(paths, folder, reader)
    documents = {e['sha256']: e for e in report['documents'].values()}
    ranking = json.loads((folder / 'GapRanking.json').read_bytes())
    loaded = {}
    def document(pin):
        entry = documents.get(pin)
        if entry is None:
            return None
        if pin not in loaded:
            loaded[pin] = json.loads((folder / 'Output' / entry['directory'] / 'document.json').read_bytes())
        return loaded[pin]
    rows_ = [row for row in ranking['ranked'] if matches(row, criteria)][:10]
    targets = {}
    for pin, _ in sources:
        target = targets.setdefault(pin, {'reasons': set(), 'codes': set(), 'classes': {}, 'neutral': False})
        for row in rows_:
            if pin not in row['sources']:
                continue
            kind = kind_of(row, documents.get(pin))
            target['neutral'] = True
            if kind in ('held_reader_exception', 'strict_read_failure', 'reader_finding', 'unclassified'):
                target['reasons'].add(row['reason'])
            if kind == 'reader_finding':
                target['codes'].add('sldprt.native_record_unresolved' if row['stage'] == 'missing_name_record' else row['stage'])
            if kind in ('absent_without_finding', 'unresolved_document_value') and document(pin):
                for path in row['sources'][pin]['evidence']:
                    where = located(document(pin), path, kind)
                    if where:
                        target['classes'][where[0]] = where[1] if kind == 'absent_without_finding' else target['classes'].get(where[0])
    results = {}
    for pin, path in sources:
        target = targets[pin]
        results[pin] = run_probe(path, pin, Path(reader['root']), {'reasons': sorted(target['reasons']), 'codes': sorted(target['codes']),
                                                                   'classes': sorted(target['classes'].items()), 'neutral': target['neutral']}, probes)
    found = {}
    for row in rows_:
        for pin, _ in sources:
            if pin in row['sources']:
                item = occurrence(row, kind_of(row, documents.get(pin)), pin, documents.get(pin), document(pin), results[pin])
                found.setdefault(row['gap'], []).append(item)
    watch = sorted({(f['origin'], f['module'], f['function']) for items in found.values() for item in items
                    for f in ((item.get('stop') or {}).get('raising_frame'), (item.get('stop') or {}).get('reader_frame'))
                    if isinstance(f, dict) and f['origin'] != 'python'})
    for pin, path in nominated:
        results[pin] = run_probe(path, pin, Path(reader['root']), {'reasons': [], 'codes': [], 'classes': [], 'watch': watch,
                                                                   'neutral': bool(watch)}, probes)
    named = {pin: relative(path) for pin, path in sources + nominated}
    read = [{'sha256': pin, 'path': named[pin], 'strict': (documents.get(pin) or {}).get('strict', False),
             'read_errors': [e.strip().splitlines()[-1][:240] for e in (documents.get(pin) or {}).get('errors', [])]} for pin, _ in sources]
    gaps = []
    for row in rows_:
        failing = [pin for pin, _ in sources if pin in row['sources']]
        occurrences = found.get(row['gap'], [])
        grouped = {}
        for item in occurrences:
            group = grouped.setdefault(stop_signature(item), {'kind': item['kind'], 'sources': 0, 'source_sha256': [], 'example': item})
            group['sources'] += 1
            group['source_sha256'].append(item['sha256'])
        groups = sorted(({'signature': k, **v} for k, v in grouped.items()), key=lambda g: (-g['sources'], g['signature']))
        passing = [pin for pin, _ in nominated if pin in documents and documents[pin]['strict'] and pin not in row['sources']
                   and (not row['owner'] or any(signature(s) == row['owner'] for s in rows(document(pin).get('feature_timeline'))))]
        also = [pin for pin, _ in nominated if pin in row['sources']]
        observed = observations([facts(i['sha256'], document(i['sha256']), results[i['sha256']], row, [i['stop']] if i.get('stop') else [])
                                 for i in occurrences], [facts(p, document(p), results[p], row) for p in passing])
        gaps.append({'gap': row['gap'], 'stage': row['stage'], 'reason': row['reason'], 'owner': row['owner'], 'field': row.get('field'),
                     'reproduced_on': failing, 'not_reproduced_on': [pin for pin, _ in sources if pin not in row['sources']],
                     'groups': groups, 'comparison': {'label': 'observations, not proven causes',
                                                      'passing_parts': [{'sha256': p, 'path': named[p]} for p in passing],
                                                      'nominated_parts_that_also_stop': [{'sha256': p, 'path': named[p]} for p in also],
                                                      'observations': observed},
                     'likely_cause': hypothesis(groups, observed, len(failing), len(passing)),
                     'next_steps': next_steps(groups, observed, command), 'gap_status': 'open'})
    result = {'schema_version': 1, 'scope': 'research_only', 'capture_authorized': False, 'native_acceptance': 'not_established',
              'fix_claimed': False, 'reader_edited': False, 'reader_revision': revision, 'request': criteria,
              'sources': {'limit': limit_note, 'read': read, 'refused': refused}, 'gaps': gaps, 'limits': LIMIT}
    atomic(output / 'ReaderStops.json', result)
    publish(output / 'ReaderStops.md', markdown(result))
    return result, results


def markdown(report):
    lines = ['# Reader stop investigation', '',
             f"Pinned reader {report['reader_revision']}. {LIMIT} Native acceptance: not established.", '']
    sources = report['sources']
    lines += ['## Sources', '', f"Re-read strictly: {len(sources['read'])} ({sources['limit']}).",
              *[f"- {s['path']} ({s['sha256'][:16]}), strict read {'succeeded' if s['strict'] else 'failed'}" for s in sources['read']]]
    if sources['refused']:
        lines += [f"- Refused {len(sources['refused'])}: " + '; '.join(f"{r['sha256'][:16]} {r['reason']}" for r in sources['refused'][:12])]
    if not report['gaps']:
        lines += ['', 'The selected gap did not appear in any strict re-read.']
    for gap in report['gaps']:
        owner = gap['owner'] or {}
        lines += ['', f"## Gap {gap['gap']}: {gap['reason']}", '',
                  f"Stage {gap['stage']}; owner {owner.get('native_type') or 'none'} {owner.get('native_class') or ''}".rstrip() + '.',
                  f"The stop appeared on {len(gap['reproduced_on'])} of the re-read sources. The gap stays open.", '']
        for number, group in enumerate(gap['groups'], 1):
            item = group['example']
            stop, finding = item.get('stop') or {}, item.get('finding')
            lines.append(f"### Group {number}: {group['kind'].replace('_', ' ')} on {group['sources']} source(s)")
            lines.append('')
            if stop.get('exception'):
                lines.append(f"- Exception: {stop['exception']}: {stop['message']}")
                if stop.get('cause'):
                    lines.append(f"- Caused by: {stop['cause']['exception']}: {stop['cause']['message']}")
                lines.append(f"- Reader function: {frame_text(stop['reader_frame']) if stop.get('reader_frame') else 'none in the traceback'}")
                lines.append(f"- Raised at: {frame_text(stop['raising_frame'])}")
                if stop.get('reader_stack'):
                    lines.append('- Reader call path, innermost last: ' + ' > '.join(stop['reader_stack']))
                where = stop['position']
                lines.append(f"- Position: stream {where['stream']}, offset {where['stream_offset'] if where['stream'] != 'unresolved' else where['offset']}, "
                             f"record start {where['record_start']}" + (f", record {where['record_class']} schema {where['record_schema']}" if where.get('record_class') else ''))
            elif stop.get('how') == 'not_reproduced':
                lines.append('- ' + stop['reason'])
            if finding:
                lines.append(f"- Reader finding {finding['code']}, recorded by {frame_text(finding['emitted_by'])}")
            for place in item.get('document', [])[:3]:
                lines.append(f"- Document path {place['path']}" + (f" ({place['type']}{'.' + place['field'] if place.get('field') else ''})" if place.get('type') else '')
                             + f", built by {frame_text(place['built_by'])}")
            lines.append('')
        comparison = gap['comparison']
        lines += [f"### Observed differences ({comparison['label']})", '',
                  f"Compared with {len(comparison['passing_parts'])} passing part(s) of the same kind: "
                  + (', '.join(p['path'] for p in comparison['passing_parts']) or 'none available') + '.']
        lines += [f"- {o['aspect']}: stopping {', '.join(o['stopping_parts'])}; passing {', '.join(o['passing_parts'])}"
                  + (' (separates them)' if o['separates'] else '') for o in comparison['observations'][:10]]
        if comparison['passing_parts'] and not comparison['observations']:
            lines.append('- No observed difference.')
        cause = gap['likely_cause']
        lines += ['', '### Likely cause (hypothesis, not proven)' if cause['status'] == 'hypothesis' else '### Likely cause', '', cause['statement']]
        lines += ['Evidence: ' + '; '.join(cause['evidence']) + '.'] if cause['evidence'] else []
        lines += ['', '### Suggested next steps', '', *[f"{i}. {s}" for i, s in enumerate(gap['next_steps'], 1)]]
    return '\n'.join(lines) + '\n'


def pins(output, sources, nominated, results, extra):
    seen = {}
    def add(path):
        path = Path(path).resolve(strict=True)
        seen[str(path)] = Hash(path)
    for path in (output / 'ReaderStops.json', output / 'ReaderStops.md', output / 'Read' / 'GapRanking.json', output / 'Read' / 'Output' / 'Documents.json',
                 Path(__file__), HERE / 'TypedStops.py', HERE / 'GapRanking.py', HERE.parent / 'WorkingFiles.py', *extra):
        add(path)
    index = json.loads((output / 'Read' / 'Output' / 'Documents.json').read_bytes())
    for entry in index['documents'].values():
        for name in ('document.json', 'receipt.json'):
            add(output / 'Read' / 'Output' / entry['directory'] / name)
    for pin, path in sources + nominated:
        add(path)
        add(output / 'Probes' / (pin[:16] + '.json'))
    return [{'path': k, 'sha256': v} for k, v in sorted(seen.items())]


def reader_files(report, root):
    files = set()
    for gap in report['gaps']:
        for group in gap['groups']:
            item = group['example']
            for frame in ((item.get('stop') or {}).get('reader_frame'), (item.get('finding') or {}).get('emitted_by'),
                          *(p['built_by'] for p in item.get('document', []))):
                if isinstance(frame, dict) and frame.get('origin') == 'reader':
                    files.add(Path(root) / frame['module'])
    return sorted(files)


def nominations(gate, row_owner, gap_id, ranking, finished, exclude, count, documents_of):
    candidates = {}
    for pin, part in sorted((ranking or {}).get('parts', {}).items()):
        if pin in exclude or gap_id in part.get('gaps', []):
            continue
        if row_owner and row_owner.get('native_type') not in {r[1] for r in part.get('roster', [])}:
            continue
        path = next((p for p in map(locate, part.get('paths', [])) if p is not None), None)
        candidates.setdefault(pin, path)
    accepted = gate.check(sorted(candidates.items()), want=count)[0] if count else []
    for pin, path in sorted(finished.items()):
        if len(accepted) >= count:
            break
        if pin not in exclude and pin not in candidates and (not row_owner or documents_of(pin, row_owner)):
            accepted += gate.check([(pin, path)])[0]
    return accepted


def finished_index(paths):
    """Source locations and owner checks from finished strict reads (Documents.json)."""
    found, owners = {}, {}
    for index in paths:
        run = json.loads(Path(index).read_bytes())
        for name, entry in sorted(run.get('documents', {}).items()):
            if not entry.get('strict') or not name.lower().endswith('.sldprt') or NAMES.search(name):
                continue
            path = locate(name)
            if path is not None:
                found.setdefault(entry['sha256'], path)
                owners.setdefault(entry['sha256'], Path(index).parent / entry['directory'] / 'document.json')
    def has_owner(pin, owner):
        try:
            document = json.loads(owners[pin].read_bytes())
        except (OSError, KeyError, ValueError):
            return False
        return any(signature(s) == owner for s in rows(document.get('feature_timeline')))
    return found, has_owner


def execute(args, job, index, selection_path, ranking_path):
    selection_raw, ranking_raw = selection_path.read_bytes(), ranking_path.read_bytes()
    selection, ranking = json.loads(selection_raw), json.loads(ranking_raw)
    ranking_hash = Hash(ranking_path)
    require(selection['schema_version'] == ranking['schema_version'] == 1 and selection['capture_authorized'] is False
            and ranking['capture_authorized'] is False and selection['ranking_sha256'] == ranking_hash, 'selection and ranking do not match')
    require(0 <= index < len(selection['decisions']) == len(ranking['ranked']), 'invalid decision index')
    decision, gap = selection['decisions'][index], ranking['ranked'][index]
    require(decision['decision'] == 'investigate_reader' and decision['capture_authorized'] is False and not os.environ.get('GAP_PHASE'),
            'not an investigate_reader decision')
    require(all(decision.get(k) == gap.get(k) for k in ('gap', 'stage', 'reason', 'owner', 'files', 'designs', 'blocked'))
            and sorted(decision['sources']) == sorted(gap['sources']) and decision.get('usable_sources') == gap.get('usable_sources')
            and set(decision['usable_sources']) <= set(decision['sources']), 'decision differs from ranking')
    revision = ranking['reader_revision']
    require(revision == args.reader_revision, 'reader revision differs from ranking')
    basis = gap_identity(decision, ranking, selection.get('experiments'), worker=os.environ.get('GAP_WORKER') or None,
                         rerun=os.environ.get('GAP_RERUN') or None)
    require(job == 'gap-' + digest(basis), 'job identity does not match selected decision')
    reader = {'root': str(args.reader_root), 'revision': revision}
    CheckedReader(reader)
    gate = Gate(args.exposure_store)
    finished, has_owner = finished_index(args.passing_from)
    located_ = {}
    for pin in sorted(decision['sources']):
        recorded = (ranking.get('parts', {}).get(pin) or {}).get('paths', [])
        located_[pin] = next((p for p in map(locate, recorded) if p is not None), finished.get(pin))
    sources, refused = gate.check([(pin, located_[pin]) for pin in sorted(decision['usable_sources'])],
                                  set(decision['usable_sources']), args.limit)
    reserved = len(decision['sources']) - len(decision['usable_sources'])
    note = (f"at most {args.limit} of {len(decision['usable_sources'])} usable sources in hash order; "
            f"{reserved} other source(s) are in reserved splits and were not opened")
    if not sources:
        return 'waiting_evidence', (f"No usable source of gap {gap['gap']} could be re-read: " + '; '.join(
            f"{r['sha256'][:16]} {r['reason']}" for r in refused)[:1500] + '. The gap stays open. ' + LIMIT), []
    nominated = nominations(gate, gap['owner'], gap['gap'], ranking, finished, set(decision['sources']), args.passing, has_owner)
    output = job_directory(args.output, job, create=True, fresh=True)
    criteria = {'gap': gap['gap'], 'stage': gap['stage'], 'reason': gap['reason'], 'owner': gap['owner'], 'field': gap.get('field'),
                'decision': 'investigate_reader'}
    command = ('ReaderStopWorker.py ' + ' '.join('--source ' + relative(p) for _, p in sources)
               + ''.join(' --compare ' + relative(p) for _, p in nominated) + ' --reason "' + gap['reason'] + '"')
    report, results = investigate(output, reader, revision, criteria, sources, refused, nominated, note, command)
    CheckedReader(reader)
    require(selection_path.read_bytes() == selection_raw and ranking_path.read_bytes() == ranking_raw, 'selection or ranking changed during run')
    evidence = pins(output, sources, nominated, results, reader_files(report, args.reader_root))
    found = report['gaps'][0] if report['gaps'] else None
    groups = len(found['groups']) if found else 0
    reproduced = len(found['reproduced_on']) if found else 0
    reason = (f"Investigation report written for gap {gap['gap']} ({gap['stage']}): strictly re-read {len(sources)} of "
              f"{len(decision['usable_sources'])} usable sources, {len(refused)} refused; the stop reproduced on {reproduced} "
              f"in {groups} group(s); {len(found['comparison']['passing_parts']) if found else 0} passing part(s) compared. "
              f"The gap itself stays open and no fix is claimed; any cause in the report is a hypothesis. {LIMIT}")
    return 'completed', reason, evidence


def one_shot(args):
    require(args.source and (args.reason or args.stage), 'give --source and --reason or --stage')
    require(len(args.source) <= args.limit, f'at most {args.limit} sources')
    reader = {'root': str(args.reader_root), 'revision': args.reader_revision}
    CheckedReader(reader)
    gate = Gate(args.exposure_store)
    given = [p if p.is_absolute() else (Path.cwd() / p) for p in args.source + args.compare]
    named = [p for p in given if NAMES.search(str(p))]
    require(not named, 'refused: path names a reserved set: ' + ', '.join(map(str, named)))
    pairs = [(Hash(p), p.absolute()) for p in given]
    accepted, refused = gate.check(pairs)
    require(not refused, 'refused: ' + '; '.join(f"{relative(dict(pairs)[r['sha256']])} {r['reason']}" for r in refused))
    sources, nominated = accepted[:len(args.source)], accepted[len(args.source):]
    request = {'sources': [pin for pin, _ in sources], 'compare': [pin for pin, _ in nominated], 'reason': args.reason, 'stage': args.stage}
    output = job_directory(args.output, 'direct-' + digest(dict(request, reader=args.reader_revision)), create=True, fresh=True)
    command = ('ReaderStopWorker.py ' + ' '.join('--source ' + relative(p) for _, p in sources)
               + ''.join(' --compare ' + relative(p) for _, p in nominated)
               + (' --reason "' + args.reason + '"' if args.reason else '') + (' --stage ' + args.stage if args.stage else ''))
    criteria = {'reason': args.reason, 'stage': args.stage}
    report, _ = investigate(output, reader, args.reader_revision, criteria, sources, [], nominated,
                            f'{len(sources)} named source(s), {len(nominated)} named comparison part(s)', command)
    CheckedReader(reader)
    print(json.dumps({'report': str(output / 'ReaderStops.json'), 'markdown': str(output / 'ReaderStops.md'),
                      'gaps': [{'gap': g['gap'], 'reason': g['reason'], 'reproduced_on': len(g['reproduced_on']), 'groups': len(g['groups'])}
                               for g in report['gaps']], 'native_acceptance': 'not_established'}, ensure_ascii=False))
    return 0


def main():
    if sys.argv[1:] == ['--probe']:
        print(json.dumps(probe(json.loads(sys.stdin.buffer.read())), sort_keys=True, ensure_ascii=False, default=str))
        return 0
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--limit', type=int, default=SOURCES, help='sources re-read per gap')
    parser.add_argument('--passing', type=int, default=PASSING, help='passing parts compared per gap')
    parser.add_argument('--passing-from', type=Path, action='append', default=[], help='finished Output/Documents.json that nominates passing parts')
    parser.add_argument('--exposure-store', type=Path, help='exposure store whose validation reservations are refused')
    parser.add_argument('--source', type=Path, action='append', default=[], help='direct mode: a part that stops')
    parser.add_argument('--compare', type=Path, action='append', default=[], help='direct mode: a part of the same kind that passes')
    parser.add_argument('--reason', help='direct mode: text of the gap reason')
    parser.add_argument('--stage', help='direct mode: gap stage')
    args = parser.parse_args()
    require(all(p.is_absolute() for p in (args.reader_root, args.output, *args.passing_from))
            and (args.exposure_store is None or args.exposure_store.is_absolute()), 'reader, output and option paths must be absolute')
    require(1 <= args.limit <= 10 and 0 <= args.passing <= 5, 'limit must be 1 to 10 and passing 0 to 5')
    if args.source or args.compare or args.reason or args.stage:
        try:
            return one_shot(args)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            print('reader stop investigation refused: ' + str(exc)[:1500], file=sys.stderr)
            return 2
    job = os.environ['GAP_JOB']
    require(re.fullmatch(r'gap-[0-9a-f]{64}', job) is not None, 'invalid job identity')
    result_path = Path(os.environ['GAP_RESULT'])
    require(result_path.is_absolute(), 'result path must be absolute')
    try:
        outcome, reason, evidence = execute(args, job, int(os.environ['GAP_INDEX']), Path(os.environ['GAP_SELECTION']), Path(os.environ['GAP_RANKING']))
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError, ImportError, subprocess.SubprocessError) as exc:
        outcome, reason, evidence = 'waiting_evidence', 'Reader stop investigation held: ' + (str(exc)[:1500] or type(exc).__name__) + '. The gap stays open. ' + LIMIT, []
    atomic(result_path, {'job': job, 'outcome': outcome, 'reason': reason, 'evidence': evidence})
    print(json.dumps({'job': job, 'outcome': outcome, 'reason': reason}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
