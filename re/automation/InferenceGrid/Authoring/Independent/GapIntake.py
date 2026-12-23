# SPDX-License-Identifier: MIT
"""Turn a watched folder of parts into one current ranked batch. Never schedules capture."""
import ast
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
from Records import digest

FIELDS = {'folder', 'state', 'reader', 'revision'}
ATTEMPTS = 2
CONTENT_LIMIT = 4 * 1024 * 1024
KEPT_BATCHES = 20


class IntakeHeld(ValueError):
    """A named intake step failed. Other parts of the controller stay usable."""


def settings(value):
    if (not isinstance(value, dict) or not FIELDS <= value.keys() or value.keys() - FIELDS - {'rank_arguments', 'timeout_seconds'}
            or any(not isinstance(value[k], str) or not Path(value[k]).is_absolute() for k in ('folder', 'state'))
            or not isinstance(value['reader'], dict) or set(value['reader']) != {'root', 'revision'}
            or not isinstance(value['revision'], str)):
        raise ValueError('invalid intake settings')
    extra, limit = value.get('rank_arguments', []), value.get('timeout_seconds', 3600)
    if not isinstance(extra, list) or any(not isinstance(x, str) for x in extra) or type(limit) is not int or not 1 <= limit <= 86400:
        raise ValueError('invalid intake rank arguments or timeout')
    if '--exposure-unchecked' in extra:
        raise ValueError('unattended intake cannot skip the exposure check')
    folder, state = Path(value['folder']).resolve(), Path(value['state']).resolve()
    if folder == state or folder in state.parents or state in folder.parents:
        raise ValueError('intake folder and state must be separate')
    return folder, state


def parts(folder):
    if not folder.is_dir():
        raise ValueError('intake folder is unavailable')
    return sorted(p for p in folder.rglob('*') if p.suffix.lower() == '.sldprt' and not p.name.startswith('~$')
                  and not p.is_symlink() and p.is_file())


def listing(folder):
    """Cheap change signal for every poll. pending() is the slower check of real content."""
    rows = []
    for path in parts(folder):
        try:
            stat = path.stat()
            rows.append([path.relative_to(folder).as_posix(), stat.st_size, stat.st_mtime_ns])
        except OSError:
            rows.append([path.relative_to(folder).as_posix(), None, None])
    return digest(rows)


def fingerprint(arguments, folders=True):
    """Pin the files and folders an argument list names. A worker's own output folder must not change its identity."""
    rows = []
    for text in arguments:
        path = Path(text)
        if not path.is_absolute() or not path.exists():
            rows.append([text, None])
        elif path.is_file():
            names = [path, path.with_name(path.name + '-wal')]
            rows.append([text, [sha256(p.read_bytes()).hexdigest() for p in names if p.is_file()]])
        elif not folders:
            rows.append([text, None])
        else:
            tree = sorted(p for p in path.rglob('*') if p.is_file())
            rows.append([text, digest([[p.relative_to(path).as_posix(), *seen(p)] for p in tree])])
    return digest(rows)


# The queue runs a worker but does not decide its answer.
QUEUE = {'GapProgress.py', 'GapIntake.py'}


def mentioned(tree):
    """Modules and files that one script names."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name.replace('.', '/') + '.py' for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            base = node.module.replace('.', '/')
            yield from (base + '.py', base + '/__init__.py', *(f'{base}/{alias.name}.py' for alias in node.names))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith(('.py', '.json')) and len(node.value) < 300:
            yield node.value


def named_files(path, raw):
    if path.suffix == '.py':
        return list(mentioned(ast.parse(raw)))
    value = json.loads(raw) if len(raw) <= CONTENT_LIMIT else None
    # A list of texts is a command that another script starts. A data file outside the repository may be written by that very command.
    return [v for v in value if Path(v).is_absolute() and (v.endswith('.py') or Path(v).resolve().is_relative_to(ROOT))] if isinstance(value, list) and all(isinstance(v, str) for v in value) else []


def dependencies(arguments):
    """Pin the rule scripts and frozen records behind a command, so a repaired rule or a new version of it is new work.

    Shared tools outside this folder are left out: a change to a capture recipe must not repeat every finished gap.
    """
    found, waiting = {}, [Path(a) for a in arguments if Path(a).is_absolute() and Path(a).suffix in ('.py', '.json')]
    while waiting:
        path = waiting.pop().resolve()
        if path in found or not path.is_file():
            continue
        raw = path.read_bytes()
        found[path] = sha256(raw).hexdigest()
        try:
            names = named_files(path, raw)
            if path.name == 'RunRuleReplay.py':
                names += [str(p) for p in path.parent.glob('Bindings/*.json')]
        except (ValueError, SyntaxError, RecursionError):
            continue
        near = (next((f / name for f in (path.parent, HERE, ROOT) if (f / name).is_file()), None) for name in names)
        waiting += [p for p in near if p is not None and p.name not in QUEUE and (p.suffix == '.json' or p.parent in (path.parent, HERE))]
    return digest(sorted([p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else str(p), pin] for p, pin in found.items()))


def seen(path):
    """Ranking reads small records from these folders. Large native archives are compared by size and times only."""
    stat = path.stat()
    if stat.st_size <= CONTENT_LIMIT:
        return [sha256(path.read_bytes()).hexdigest()]
    return [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]


def survey(value, keep=None):
    """Hash every readable part, optionally handing its exact bytes to keep(). Unstable parts are held by name."""
    folder, _ = settings(value)
    files, held = {}, {}
    for path in parts(folder):
        name = path.relative_to(folder).as_posix()
        try:
            before = path.stat()
            raw = path.read_bytes()
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or len(raw) != after.st_size:
                raise OSError('still being written')
        except OSError as error:
            held[name] = error.strerror or str(error)
            continue
        files[name] = sha256(raw).hexdigest()
        if keep:
            keep(files[name], raw)
    runner = dict(root=str(ROOT), revision=value['revision'], reader=value['reader'], working_only=True)
    rank = fingerprint(value.get('rank_arguments', []))
    key = digest(dict(sources=sorted(set(files.values())), runner=runner, rank=rank))[:24]
    return dict(files=files, held=held, runner=runner, rank=rank, key=key)


def load(path):
    return json.loads(path.read_bytes()) if path.is_file() else {}


def pending(value):
    """True when the folder content or a ranking input no longer matches the published batch."""
    _, state = settings(value)
    now, last, failed = survey(value), load(state / 'Current.json'), load(state / 'Failure.json')
    if failed.get('key') == now['key'] and failed.get('attempts', 0) >= ATTEMPTS:
        return False
    return any(last.get(k) != now[k] for k in ('key', 'files', 'held'))


@contextmanager
def owner(state):
    state.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(state / 'Intake.sqlite3', timeout=0, isolation_level=None)
    try:
        try:
            db.execute('BEGIN EXCLUSIVE')
        except sqlite3.OperationalError as error:
            raise BlockingIOError('another wake owns this intake') from error
        yield
    finally:
        db.close()


def current(state):
    """Return the current batch folder, or None when no readable part has been ranked."""
    name = load(state / 'Current.json').get('batch')
    if name is None:
        return None
    if not isinstance(name, str) or Path(name).name != name:
        raise ValueError('invalid intake pointer')
    return state / 'Batches' / name


def command(argv, limit):
    step = Path(argv[2]).name
    # A file instead of a pipe, because a surviving reader would keep a pipe open past the limit.
    with tempfile.TemporaryFile() as log:
        # Windows otherwise writes redirected output in a local code page, which cannot hold every part name.
        process = subprocess.Popen(argv, cwd=ROOT, env=dict(os.environ, PYTHONUTF8='1'), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        try:
            code = process.wait(limit)
        except subprocess.TimeoutExpired as error:
            raise IntakeHeld(f'{step} passed its {limit} second limit') from error
        finally:
            if process.poll() is None:
                stop_tree(process)
        log.seek(0)
        if code not in (0, 3):
            raise IntakeHeld(step + ' failed: ' + log.read().decode(errors='replace').strip()[-600:])


def stop_tree(process):
    """The step stays in the wake's own process group, so its descendants are stopped one by one."""
    if sys.platform == 'win32':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(process.pid)], capture_output=True)
    else:
        rows = [tuple(map(int, line.split())) for line in subprocess.check_output(['ps', '-A', '-o', 'pid=,ppid='], text=True).splitlines()]
        tree = [process.pid]
        for pid in tree:
            tree += [child for child, parent in rows if parent == pid]
        for pid in tree:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    try:
        process.wait(30)
    except subprocess.TimeoutExpired as error:
        raise IntakeHeld(f'process {process.pid} passed its limit and could not be stopped') from error


def refresh(value, atomic):
    """Read and rank when content or pins changed. The caller holds owner(state)."""
    _, state = settings(value)
    limit = value.get('timeout_seconds', 3600)
    store = state / 'Parts'
    store.mkdir(parents=True, exist_ok=True)

    def keep(pin, raw):
        target = store / (pin + '.SLDPRT')
        if not target.is_file() or sha256(target.read_bytes()).hexdigest() != pin:
            temporary = store / (pin + '.partial')
            temporary.write_bytes(raw)
            os.replace(temporary, target)
    # The reader and every worker use these exact copies, so an edit during a wake cannot mix two versions.
    now = survey(value, keep)
    files, pins = now['files'], set(now['files'].values())
    if not files:
        for path in store.iterdir():
            path.unlink(missing_ok=True)
        atomic(state / 'Current.json', dict(batch=None, key=now['key'], files={}, held=now['held']))
        return None
    # A reused ranking names these files too, so they are restored even when nothing is read again.
    home = state / ('Reads-' + digest(now['runner'])[:16])
    inputs = home / 'Parts'
    inputs.mkdir(parents=True, exist_ok=True)
    for path in inputs.iterdir():
        if path.stem not in pins:
            path.unlink()
    for pin in pins:
        target = inputs / (pin + '.SLDPRT')
        if not target.is_file() or sha256(target.read_bytes()).hexdigest() != pin:
            shutil.copyfile(store / (pin + '.SLDPRT'), target)
    batch = state / 'Batches' / now['key']
    if not batch.is_dir():
        try:
            profile = home / 'Runner.json'
            if not profile.is_file():
                atomic(profile, now['runner'])
            runs = lambda: sorted(p for p in (home / 'Runs').glob('*') if (p / 'Request.json').is_file()) if (home / 'Runs').is_dir() else []
            # One resumed run per reader and runner keeps finished reads, so a new file does not reread the old ones.
            previous = runs()
            command([sys.executable, '-B', str(HERE.parent / 'RunSolidWorks.py'), '--config', str(profile),
                     *(['--resume', str(previous[-1])] if previous else [str(inputs)])], limit)
            partial = batch.with_name(now['key'] + '.new')
            for leftover in (partial, partial.with_name(partial.name + '.partial')):
                shutil.rmtree(leftover, ignore_errors=True)
            command([sys.executable, '-B', str(HERE / 'RankGaps.py'), '--run', str(runs()[-1]), '--output', str(partial),
                     *value.get('rank_arguments', [])], limit)
            ranking = load(partial / 'Ranking.json')
            if set(ranking.get('parts', {})) | set(ranking.get('unavailable', {})) != pins:
                raise IntakeHeld('the ranking does not cover exactly the parts that were read')
            if fingerprint(value.get('rank_arguments', [])) != now['rank']:
                raise IntakeHeld('a ranking input changed while it was used')
            os.replace(partial, batch)
        except (IntakeHeld, OSError) as error:
            failed = load(state / 'Failure.json')
            attempts = failed.get('attempts', 0) + 1 if failed.get('key') == now['key'] else 1
            atomic(state / 'Failure.json', dict(key=now['key'], attempts=attempts, reason=str(error)))
            raise IntakeHeld(str(error)) from error
    (state / 'Failure.json').unlink(missing_ok=True)
    atomic(state / 'Current.json', dict(batch=now['key'], key=now['key'], files=files, held=now['held']))
    prune(state, batch, pins, home)
    return batch


def prune(state, batch, pins, home):
    """Copies and rankings can always be made again from the folder, so only recent rankings stay."""
    for path in (state / 'Parts').iterdir():
        if path.stem not in pins:
            path.unlink(missing_ok=True)
    os.utime(batch)
    older = sorted((p for p in batch.parent.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime_ns, reverse=True)[KEPT_BATCHES:]
    for path in older:
        shutil.rmtree(path, ignore_errors=True)
    # Finished reads of another reader stay; its source copies are made again if that reader returns.
    for parts_copy in state.glob('Reads-*/Parts'):
        if parts_copy.parent != home:
            shutil.rmtree(parts_copy, ignore_errors=True)
