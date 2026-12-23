# SPDX-License-Identifier: MIT
"""Find where the pinned reader stops for one offline gap, without changing the reader or claiming a fix."""
import argparse
import ast
import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
from Records import digest
from GapProgress import atomic, gap_identity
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


def replace(source, target):
    for attempt in range(10):
        try:
            os.replace(source, target)
            return
        except OSError as error:
            if getattr(error, 'winerror', None) not in (32, 33) or attempt == 9:
                raise
            time.sleep(.05 * (attempt + 1))


@contextlib.contextmanager
def staged(parent, job):
    parent.mkdir(parents=True, exist_ok=True)
    final = parent / job[:24]
    require(not final.exists() and not (parent / job).exists(), 'job output already exists: ' + str(final))
    scratch = Path(tempfile.mkdtemp(prefix='.pending-', dir=parent))
    try:
        atomic(scratch / 'identity.json', {'job': job})
        yield scratch, final
        replace(scratch, final)
    finally:
        if scratch.exists():
            shutil.rmtree(scratch)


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


def unresolved_position():
    return {'stream': 'unresolved', 'offset': 'unresolved', 'stream_offset': 'unresolved', 'record_start': 'unresolved',
                'record_class': None, 'record_schema': None, 'exposed_by': None}


def raise_site(frame, reader, streams):
    raised = frame_row(frame.f_code, frame.f_lineno, reader)
    position = unresolved_position()
    owner = None
    while frame is not None:
        row = frame_row(frame.f_code, frame.f_lineno, reader)
        if row['origin'] != raised['origin']:
            break
        loc = frame.f_locals
        node = loc.get('NodeValue') or getattr(loc.get('FrameValue'), 'NodeValue', None)
        if owner is None and hasattr(node, 'StartOffset'):
            owner = node
        cursor = cursor_of(frame)
        if cursor is not None:
            buffer, offset, name = cursor
            stream, base = stream_of(buffer, streams)
            if stream is not None and 0 <= offset <= len(buffer):
                position.update(stream=stream, offset=offset, stream_offset=base + offset,
                                exposed_by=f"RAISE event: {name} in {row['module']}:{row['function']}")
                if owner is not None and 0 <= owner.StartOffset <= offset:
                    position.update(record_start=base + owner.StartOffset, record_class=owner.ClassValue.NameValue,
                                    record_schema=owner.ClassValue.SchemaValue)
                break
        frame = frame.f_back
    return position


def describe(exc, reader, how, raised):
    causes = chain(exc)
    root = causes[-1]
    frames = [frame_row(f.f_code, line, reader) for e in reversed(causes) for f, line in tb_frames(e)]
    own = [frame_row(f.f_code, line, reader) for f, line in tb_frames(root)]
    readers = [row for row in frames if row['origin'] == 'reader']
    raising = own[-1] if own else (frames[-1] if frames else None)
    captured = raised.get(id(root))
    position, values = (captured[2:] if captured and captured[0] is root and captured[1] == raising else
                        (unresolved_position(), {}))
    return {'how': how, 'exception': type(exc).__name__, 'message': str(exc)[:500],
            'cause': {'exception': type(root).__name__, 'message': str(root)[:500]} if root is not exc else None,
            'reader_frame': next((r for r in reversed(own) if r['origin'] == 'reader'), readers[-1] if readers else None),
            'raising_frame': raising, 'reader_stack': [r['module'] + ':' + r['function'] + ':' + str(r['line']) for r in readers[-6:]],
            'position': position, 'raising_values': values}


def predicate(stop, reader):
    frame = stop.get('raising_frame') or {}
    root = reader if frame.get('origin') == 'reader' else ROOT
    if frame.get('origin') not in ('reader', 'repository'):
        return None
    try:
        tree = ast.parse((root / frame['module']).read_text(encoding='utf-8'))
    except (OSError, SyntaxError, ValueError):
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.If) or node.lineno == frame['line'] or not any(isinstance(n, ast.Raise) and n.lineno == frame['line'] for n in node.body):
            continue
        condition = ast.unparse(node.test)
        values = stop['raising_values']
        if condition == 'ClassValue.SchemaValue not in Allowed' and frame['function'] == 'CheckBodyMut' and 'class' in values:
            return {'frame': frame, 'line': node.lineno, 'condition': condition, 'class': values['class'], 'values': values}
        return {'frame': frame, 'line': node.lineno, 'condition': condition,
                'values': values if condition == 'len(relations) != 1' and frame['function'] == 'profile_chain' else {}}
    return None


def predicate_values(frame):
    loc = frame.f_locals
    if frame.f_code.co_name == 'CheckBodyMut' and isinstance(loc.get('Allowed'), tuple):
        cls = loc.get('ClassValue')
        if hasattr(cls, 'SchemaValue'):
            return {'class': cls.NameValue, 'schema': cls.SchemaValue, 'allowed_schemas': list(loc['Allowed'])}
    if frame.f_code.co_name == 'profile_chain' and isinstance(loc.get('relations'), (tuple, list)):
        return {'relation_count': len(loc['relations'])}
    return {}


def guard_key(guard):
    return json.dumps([guard['frame'][k] for k in ('origin', 'module', 'function')] + [guard['line'], guard.get('class')],
                      ensure_ascii=False)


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
    stops, kept, sites, diagnostics, raised, checks = [], [], {}, [], {}, {}
    watch = {}
    for guard in targets.get('watch', []):
        origin, module, function = (guard['frame'][k] for k in ('origin', 'module', 'function'))
        watch.setdefault((str((reader if origin == 'reader' else ROOT) / module), function), []).append(guard)
    monitoring = sys.monitoring
    tool = 4
    def raising(code, offset, exc):
        if not reasons or id(exc) in raised:
            return
        frame = sys._getframe(1)
        row = frame_row(code, frame.f_lineno, reader)
        if row['origin'] != 'python' and texts(exc) & reasons:
            raised[id(exc)] = (exc, row, raise_site(frame, reader, streams), predicate_values(frame))
    def handled(code, offset, exc):
        if reasons and not any(exc is k for k in kept) and texts(exc) & reasons:
            kept.append(exc)
            stops.append(describe(exc, reader, 'handled', raised))
    def started(code, offset):
        if (code.co_filename, code.co_qualname) not in watch:
            return monitoring.DISABLE
        monitoring.set_local_events(tool, code, monitoring.events.LINE)
    def checked(code, line):
        for guard in watch[(code.co_filename, code.co_qualname)]:
            if line not in (guard['line'], guard['frame']['line']):
                continue
            values = predicate_values(sys._getframe(1)) if guard['values'] else {}
            if values.get('class') != guard.get('class'):
                continue
            check = checks.setdefault(guard_key(guard), {'executions': 0, 'rejections': 0, 'values': []})
            if line == guard['line']:
                check['executions'] += 1
                if values and values not in check['values'] and len(check['values']) < 8:
                    check['values'].append(values)
            if line == guard['frame']['line']:
                check['rejections'] += 1
    held = traced(dict(targets['classes']), set(targets['codes']), reader, sites, diagnostics)
    monitoring.use_tool_id(tool, 'ReaderStopWorker')
    monitoring.register_callback(tool, monitoring.events.RAISE, raising)
    monitoring.register_callback(tool, monitoring.events.EXCEPTION_HANDLED, handled)
    monitoring.register_callback(tool, monitoring.events.PY_START, started)
    monitoring.register_callback(tool, monitoring.events.LINE, checked)
    events = (monitoring.events.RAISE | monitoring.events.EXCEPTION_HANDLED) if reasons else 0
    monitoring.set_events(tool, events | (monitoring.events.PY_START if watch else 0))
    escaped = None
    try:
        with tempfile.TemporaryDirectory(prefix='rs-') as scratch, contextlib.redirect_stdout(io.StringIO()):
            WorkingFiles.ReadOne(source, source.parent, Path(scratch) / 'Document.json', True, expected, True)
    except Exception as error:
        escaped = describe(error, reader, 'escaped', raised)
    finally:
        monitoring.set_events(tool, 0)
        monitoring.free_tool_id(tool)
        for cls, original in held:
            cls.__init__ = original
    constructions = {}
    for wire, value in sorted(sites.items()):
        if value['status'] != 'traced':
            constructions[wire] = value
            continue
        listed = sorted(({'builder': json.loads(k), 'built': n, 'field_unset': m} for k, (n, m) in value['sites'].items()),
                        key=lambda r: (-r['built'], json.dumps(r['builder'], sort_keys=True)))
        constructions[wire] = {'status': 'traced', 'field': value['field'], 'sites': listed}
    return {'stops': stops, 'escaped': escaped, 'diagnostics': diagnostics, 'constructions': constructions,
            'checks': checks}


def probe(request):
    reader = Path(request['reader']).resolve(strict=True)
    source, expected = Path(request['source']), request['sha256']
    sys.path.insert(0, str(reader / 'src'))
    accepted, refused = Gate(request['exposure_store']).check([(expected, source)])
    require(accepted and not refused, 'probe source refused: ' + str(refused))
    CheckedReader({'root': str(reader), 'revision': request['revision']})
    typed = TypedStops.worker(str(source), expected, str(reader))
    result = {'typed': typed}
    if request['targets']['neutral']:
        from convert.adapters.solidworks.Container.Container import SldprtArchive
        raw = source.read_bytes()
        require(TypedStops.digest(raw) == expected, 'source changed before probing')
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


def git(*args, binary=False):
    options = {} if binary else {'encoding': 'utf-8'}
    return subprocess.run(['git', '--no-replace-objects', '--literal-pathspecs', '-C', str(ROOT), *args],
                          capture_output=True, check=True, **options).stdout


def tracked_blob(path):
    name = path.relative_to(ROOT).as_posix()
    entries = git('ls-files', '--stage', '-z', '--', name).split('\0')
    for entry in filter(None, entries):
        meta, listed = entry.split('\t', 1)
        mode, blob, stage = meta.split()
        if listed == name and mode in ('100644', '100755') and stage == '0':
            return blob
    return None


def locate(recorded):
    parts = [p for p in re.split(r'[\\/]', str(recorded)) if p]
    if NAMES.search(str(recorded)) or '..' in parts:
        return None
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
    """Establish identity and custody from repository metadata before opening a working part."""
    def __init__(self, store):
        assets = json.loads(TypedStops.MANIFEST.read_bytes())['assets']
        reserved = [a for a in assets if a.get('split') in ('holdout', 'quarantine')]
        self.reserved = {'paths': {str(ROOT / a['path']).replace('\\', '/').lower() for a in reserved},
                         'hashes': {a['sha256'] for a in reserved}}
        self.blobs = {a['git_blob']: a['sha256'] for a in assets if a.get('git_blob')}
        self.store = store

    def admit(self, pin, path):
        require(path is not None, 'no tracked copy of this source in the repository')
        require(not NAMES.search(str(path)), 'path names a reserved set')
        require(not TypedStops.excluded(path, self.reserved), 'corpus marks it holdout or quarantine')
        require(path.suffix.lower() == '.sldprt' and path.is_relative_to(ROOT) and '..' not in path.parts,
                'not a part path in this repository')
        require(path.resolve(strict=True) == path, 'path redirects to a different canonical path')
        for component in (path, *path.parents):
            if component == ROOT:
                break
            require(not component.is_symlink() and not component.is_junction(), 'path redirects to a different canonical path')
        require(stat.S_ISREG(path.lstat().st_mode), 'not a regular file')
        blob = tracked_blob(path)
        require(blob, 'not tracked in this repository as a regular file')
        if pin is not None:
            self.admit_pin(pin)
        # The SHA-256 is of the indexed Git object, never of an unadmitted working part.
        indexed_pin = self.blobs.get(blob)
        if indexed_pin is None:
            indexed_pin = self.blobs[blob] = TypedStops.digest(git('cat-file', 'blob', blob, binary=True))
        require(pin is None or pin == indexed_pin, 'indexed source differs from the recorded hash')
        self.admit_pin(indexed_pin)
        return indexed_pin

    def admit_pin(self, pin):
        require(pin not in self.reserved['hashes'], 'corpus marks it holdout or quarantine')
        held = exposure(self.store, [pin])
        require(pin not in held, 'exposure store reserves it for ' + held.get(pin, 'validation'))

    def check(self, candidates, want=None):
        accepted, refused, seen = [], [], set()
        for pin, path in candidates:
            if want is not None and len(accepted) >= want:
                break
            try:
                indexed_pin = self.admit(pin, path)
                require(Hash(path) == indexed_pin, 'source bytes differ from the indexed hash')
            except (OSError, RuntimeError, ValueError) as error:
                refused.append({'sha256': pin or 'unknown', 'reason': str(error)})
                continue
            if indexed_pin not in seen:
                accepted.append((indexed_pin, path))
                seen.add(indexed_pin)
        return accepted, refused


def run_probe(source, pin, reader, revision, targets, folder, store):
    request = {'source': str(source), 'sha256': pin, 'reader': str(reader), 'revision': revision, 'exposure_store': str(store) if store else None,
               'targets': targets}
    process = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(Path(__file__).resolve()), '--probe'], input=json.dumps(request),
                             cwd=reader, capture_output=True, encoding='utf-8', timeout=900)
    require(process.returncode == 0, 'probe failed for ' + pin[:16] + ': ' + process.stderr[-600:])
    result = json.loads(process.stdout)
    atomic(folder / (pin[:16] + '.json'), result)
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
    if kind in ('held_reader_exception', 'strict_read_failure', 'reader_finding', 'unclassified'):
        stops = [s for s in neutral.get('stops', []) + [neutral.get('escaped')] if s and (
            {normalize(s['message'][:240]), normalize(s['message']), normalize(s['exception'] + ': ' + s['message'])} & {row['reason']})]
        if stops:
            item['stop'] = stops[0]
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


def facts(pin, document, result, row):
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


def hypothesis(groups, failing):
    lead = groups[0] if groups else None
    guard = (lead or {}).get('example', {}).get('predicate')
    evidence = [f"{lead['sources']} of {failing} re-read sources stop the same way"] if lead else []
    if not guard or not guard['values']:
        return {'status': 'none', 'statement': 'No rejecting predicate with observed operands was identified.',
                'evidence': evidence, 'proven': False}
    values = guard['values']
    if guard['condition'] == 'len(relations) != 1':
        statement = f"The guard requires one relation; this record has {values['relation_count']}."
    else:
        statement = f"The guard found {values['class']} schema {values['schema']} outside its allowed schemas {values['allowed_schemas']}."
    evidence.append(guard['condition'] + ': ' + json.dumps(values, sort_keys=True))
    return {'status': 'hypothesis', 'statement': statement, 'evidence': evidence, 'proven': False}


def comparisons(pin, name, groups, result):
    checks = (result.get('neutral') or {}).get('checks', {})
    measured = []
    for group in groups:
        guard = group['example'].get('predicate')
        if guard is None:
            measured.append({'group': group['signature'], 'classification': 'unmeasured', 'executions': None, 'rejections': None, 'values': []})
            continue
        hit = checks.get(guard_key(guard), {'executions': 0, 'rejections': 0, 'values': []})
        classification = ('absence_control' if hit['executions'] == 0 else
                          'check_rejected' if hit['rejections'] else 'check_reached_without_target_stop')
        measured.append({'group': group['signature'], 'classification': classification, **hit})
    return {'sha256': pin, 'path': name, 'checks': measured}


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
        steps.append('Other differences are descriptive; they are not evidence of a rejecting condition.')
    steps.append('Reproduce with: ' + command)
    steps.append('Any reader change needs its own gated replay; this report closes nothing.')
    return steps


def investigate(output, reader, revision, criteria, sources, refused, nominated, limit_note, command, store):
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
        results[pin] = run_probe(path, pin, Path(reader['root']), revision, {'reasons': sorted(target['reasons']), 'codes': sorted(target['codes']),
                                                                   'classes': sorted(target['classes'].items()), 'neutral': target['neutral']}, probes, store)
    found = {}
    for row in rows_:
        for pin, _ in sources:
            if pin in row['sources']:
                item = occurrence(row, kind_of(row, documents.get(pin)), pin, documents.get(pin), document(pin), results[pin])
                item['predicate'] = predicate(item.get('stop', {}), Path(reader['root']))
                found.setdefault(row['gap'], []).append(item)
    guards = [i['predicate'] for items in found.values() for i in items if i['predicate']]
    watch = list({guard_key(g): g for g in guards}.values())
    for pin, path in nominated:
        results[pin] = run_probe(path, pin, Path(reader['root']), revision, {'reasons': [], 'codes': [], 'classes': [], 'watch': watch,
                                                                   'neutral': bool(watch)}, probes, store)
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
        observed = observations([facts(i['sha256'], document(i['sha256']), results[i['sha256']], row)
                                 for i in occurrences], [facts(p, document(p), results[p], row) for p in passing])
        gaps.append({'gap': row['gap'], 'stage': row['stage'], 'reason': row['reason'], 'owner': row['owner'], 'field': row.get('field'),
                     'reproduced_on': failing, 'not_reproduced_on': [pin for pin, _ in sources if pin not in row['sources']],
                     'groups': groups, 'comparison': {'label': 'other differences, not proposed causes',
                                                      'controls': [comparisons(p, named[p], groups, results[p]) for p in passing],
                                                      'nominated_parts_that_also_stop': [{'sha256': p, 'path': named[p]} for p in also],
                                                      'observations': observed},
                     'likely_cause': hypothesis(groups, len(failing)),
                     'next_steps': next_steps(groups, observed, command), 'gap_status': 'open'})
    result = {'schema_version': 1, 'scope': 'research_only', 'capture_authorized': False, 'native_acceptance': 'not_established',
              'fix_claimed': False, 'reader_edited': False, 'reader_revision': revision, 'request': criteria,
              'sources': {'limit': limit_note, 'read': read, 'refused': refused}, 'gaps': gaps, 'limits': LIMIT}
    atomic(output / 'ReaderStops.json', result)
    (output / 'ReaderStops.md').write_text(markdown(result), encoding='utf-8', newline='\n')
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
                             f"record start {where['record_start']} (source: {where['exposed_by'] or 'unresolved'})" + (f", record {where['record_class']} schema {where['record_schema']}" if where.get('record_class') else ''))
            elif stop.get('how') == 'not_reproduced':
                lines.append('- ' + stop['reason'])
            if finding:
                lines.append(f"- Reader finding {finding['code']}, recorded by {frame_text(finding['emitted_by'])}")
            for place in item.get('document', [])[:3]:
                lines.append(f"- Document path {place['path']}" + (f" ({place['type']}{'.' + place['field'] if place.get('field') else ''})" if place.get('type') else '')
                             + f", built by {frame_text(place['built_by'])}")
            lines.append('')
        comparison = gap['comparison']
        lines += ['### Comparison controls', '']
        for control in comparison['controls']:
            lines.append(f"- {control['path']}: " + '; '.join(
                f"group {n}: {check['classification'].replace('_', ' ')}, check executions "
                f"{check['executions'] if check['executions'] is not None else 'unmeasured'}"
                + (f", rejections {check['rejections']}" if check['rejections'] is not None else '')
                + (f", {json.dumps(check['values'], sort_keys=True)}" if check['values'] else '')
                for n, check in enumerate(control['checks'], 1)))
        if not comparison['controls']:
            lines.append('- No comparison control available.')
        lines += ['', '### Other differences (not proposed causes)', '']
        lines += [f"- {o['aspect']}: stopping {', '.join(o['stopping_parts'])}; comparison {', '.join(o['passing_parts'])}"
                  for o in comparison['observations'][:10]]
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
        if pin in exclude or part.get('split') in ('holdout', 'quarantine') or gap_id in part.get('gaps', []):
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
    split_excluded = {pin for pin, part in ranking['parts'].items() if part.get('split') in ('holdout', 'quarantine')}
    usable = set(decision['usable_sources']) - split_excluded
    sources, refused = gate.check([(pin, located_[pin]) for pin in sorted(usable)], want=args.limit)
    reserved = len(decision['sources']) - len(usable)
    note = (f"at most {args.limit} of {len(usable)} usable sources in hash order; "
            f"{reserved} other source(s) are in reserved splits and were not opened")
    if not sources:
        return 'waiting_evidence', (f"No usable source of gap {gap['gap']} could be re-read: " + '; '.join(
            f"{r['sha256'][:16]} {r['reason']}" for r in refused)[:1500] + '. The gap stays open. ' + LIMIT), []
    excluded = set(decision['sources']) | split_excluded
    nominated = nominations(gate, gap['owner'], gap['gap'], ranking, finished, excluded, args.passing, has_owner)
    criteria = {'gap': gap['gap'], 'stage': gap['stage'], 'reason': gap['reason'], 'owner': gap['owner'], 'field': gap.get('field'),
                'decision': 'investigate_reader'}
    command = ('ReaderStopWorker.py ' + ' '.join('--source ' + relative(p) for _, p in sources)
               + ''.join(' --compare ' + relative(p) for _, p in nominated) + ' --reason "' + gap['reason'] + '"')
    with staged(args.output, job) as (output, final):
        report, results = investigate(output, reader, revision, criteria, sources, refused, nominated, note, command, gate.store)
        CheckedReader(reader)
        require(selection_path.read_bytes() == selection_raw and ranking_path.read_bytes() == ranking_raw, 'selection or ranking changed during run')
        evidence = pins(output, sources, nominated, results, reader_files(report, args.reader_root))
        for item in evidence:
            path = Path(item['path'])
            if path.is_relative_to(output):
                item['path'] = str(final / path.relative_to(output))
    evidence.sort(key=lambda item: item['path'])
    found = report['gaps'][0] if report['gaps'] else None
    groups = len(found['groups']) if found else 0
    reproduced = len(found['reproduced_on']) if found else 0
    reason = (f"Investigation report written for gap {gap['gap']} ({gap['stage']}): strictly re-read {len(sources)} of "
              f"{len(decision['usable_sources'])} usable sources, {len(refused)} refused; the stop reproduced on {reproduced} "
              f"in {groups} group(s); {len(found['comparison']['controls']) if found else 0} comparison control(s). "
              f"The gap itself stays open and no fix is claimed; any cause in the report is a hypothesis. {LIMIT}")
    return 'completed', reason, evidence


def one_shot(args):
    require(args.source and (args.reason or args.stage), 'give --source and --reason or --stage')
    reader = {'root': str(args.reader_root), 'revision': args.reader_revision}
    CheckedReader(reader)
    gate = Gate(args.exposure_store)
    given = [p if p.is_absolute() else (Path.cwd() / p) for p in args.source + args.compare]
    admitted = []
    for path in given:
        try:
            admitted.append((gate.admit(None, path), path))
        except (OSError, ValueError, RuntimeError) as error:
            raise ValueError(f'refused: {relative(path)}: {error}') from error
    seen, checked = set(), set()
    def unique(pairs):
        selected = []
        for pin, path in pairs:
            if path not in checked:
                require(Hash(path) == pin, f'source bytes differ from the indexed hash: {relative(path)}')
                checked.add(path)
            if pin not in seen:
                selected.append((pin, path))
                seen.add(pin)
        return selected
    sources = unique(admitted[:len(args.source)])
    require(len(sources) <= args.limit, f'at most {args.limit} distinct sources')
    nominated = unique(admitted[len(args.source):])
    request = {'sources': [pin for pin, _ in sources], 'compare': [pin for pin, _ in nominated], 'reason': args.reason, 'stage': args.stage}
    job = 'direct-' + digest(dict(request, reader=args.reader_revision))
    command = ('ReaderStopWorker.py ' + ' '.join('--source ' + relative(p) for _, p in sources)
               + ''.join(' --compare ' + relative(p) for _, p in nominated)
               + (' --reason "' + args.reason + '"' if args.reason else '') + (' --stage ' + args.stage if args.stage else ''))
    criteria = {'reason': args.reason, 'stage': args.stage}
    with staged(args.output, job) as (output, final):
        report, _ = investigate(output, reader, args.reader_revision, criteria, sources, [], nominated,
                                f'{len(sources)} distinct named source(s), {len(nominated)} distinct comparison part(s)', command, gate.store)
        CheckedReader(reader)
    print(json.dumps({'report': str(final / 'ReaderStops.json'), 'markdown': str(final / 'ReaderStops.md'),
                      'gaps': [{'gap': g['gap'], 'reason': g['reason'], 'reproduced_on': len(g['reproduced_on']), 'groups': len(g['groups'])}
                               for g in report['gaps']], 'native_acceptance': 'not_established'}, ensure_ascii=False))
    return 0


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    if sys.argv[1:] == ['--probe']:
        print(json.dumps(probe(json.loads(sys.stdin.buffer.read().decode('utf-8'))), sort_keys=True, ensure_ascii=False, default=str))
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
