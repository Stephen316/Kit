import hashlib
import json
import os
import pathlib
import secrets

from KnownWer import ReadRegular


def Archive(directory, raw):
    directory = pathlib.Path(directory)
    directory.mkdir(exist_ok=True)
    path = directory / (hashlib.sha256(raw).hexdigest() + '.json')
    if path.exists():
        if ReadRegular(path) != raw:
            raise ValueError('host history archive changed')
    else:
        with path.open('xb') as output:
            output.write(raw)
            output.flush()
            os.fsync(output.fileno())
    return path


def Publish(path, value, *, expected=None):
    path = pathlib.Path(path)
    raw = json.dumps(value, indent=2, allow_nan=False).encode()
    directory = path.parent / (path.stem + 'Journal')
    if path.exists():
        previous = ReadRegular(path)
        if expected is not None and hashlib.sha256(previous).hexdigest() != expected:
            raise ValueError('host state changed during transition')
        Archive(directory, previous)
    elif expected is not None:
        raise ValueError('host state disappeared during transition')
    Archive(directory, raw)
    temporary = path.with_name(path.name + '.' + secrets.token_hex(8) + '.next')
    with temporary.open('xb') as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())
    if path.exists() and expected is not None and hashlib.sha256(ReadRegular(path)).hexdigest() != expected:
        raise ValueError('host state changed before pointer replacement')
    temporary.replace(path)


def CommitHost(host, receipt):
    previous = ReadRegular(host.receipt) if host.receipt.exists() else None
    if previous is not None and json.loads(previous) != host.fallback:
        raise ValueError('host pointer changed before transition')
    if previous is not None:
        receipt['previous_sha256'] = hashlib.sha256(previous).hexdigest()
    Publish(host.receipt, receipt, expected=None if previous is None else hashlib.sha256(previous).hexdigest())
    host.fallback = receipt
