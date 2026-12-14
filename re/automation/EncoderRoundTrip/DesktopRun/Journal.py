import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path
import subprocess
import uuid


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path, value, exclusive=False):
    path = Path(path)
    data = json.dumps(value, sort_keys=True, allow_nan=False).encode() + b'\n'
    if exclusive:
        with path.open('xb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        return
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        save(temporary, value, True)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def revision(root):
    return subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True, timeout=30).strip()


def check_pins(plan):
    root = Path(plan['root'])
    expected = root / 're/automation/EncoderRoundTrip/Programme.py'
    if Path(plan['programme']).resolve(strict=True) != expected.resolve(strict=True):
        raise ValueError('reader writer entry point is outside its saved checkout')
    if revision(root) != plan['revision']:
        raise ValueError('reader writer checkout revision differs from saved plan')
    for key in ('source', 'template', 'programme'):
        if digest(plan[key]) != plan[key + '_sha256']:
            raise ValueError(key + ' differs from saved plan')
    changes = subprocess.check_output(
        ['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all', '--', 'src', 're/automation'],
        text=True, timeout=30,
    )
    if changes.strip():
        raise ValueError('reader writer runtime has uncommitted changes')



@contextmanager
def hold(directory):
    with (directory / 'DesktopProgramme.lock').open('a+b') as stream:
        stream.seek(0)
        if os.name == 'nt':
            import msvcrt
            if stream.read(1) == b'':
                stream.write(b'0')
                stream.flush()
            stream.seek(0)
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                raise ValueError('reader writer programme already has an owner') from error
        else:
            import fcntl
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                raise ValueError('reader writer programme already has an owner') from error
        try:
            yield
        finally:
            if os.name == 'nt':
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def action(directory):
    if (directory / 'DesktopProgrammeStop.json').exists():
        return 'stopped'
    if (directory / 'DesktopProgrammePause.json').exists():
        return 'paused'
    return None
