# SPDX-License-Identifier: MIT
"""Run one pinned rule entry on one part in its own process, so every module it uses is visible and pinned."""
import importlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]


def observe(rule, entry, source):
    request = dict(reader=rule['reader_root'], path=entry['path'], function=entry['function'], source=str(source),
                   pinned=[p['path'] for p in rule['implementation']])
    run = subprocess.run([sys.executable, '-B', str(Path(__file__).resolve())], input=json.dumps(request), capture_output=True, text=True)
    if run.returncode:
        raise ValueError(run.stderr.strip()[-600:])
    return json.loads(run.stdout.splitlines()[-1])


def main():
    request = json.load(sys.stdin)
    reader = Path(request['reader']).resolve() / 'src'
    sys.path[:0] = [str(reader), str(HERE), str(HERE.parent), str(HERE.parents[1]), str(HERE.parents[2])]
    module = importlib.import_module(Path(request['path']).stem)
    if Path(module.__file__).resolve() != (ROOT / request['path']).resolve():
        raise ValueError('another module shadows the rule')
    result = getattr(module, request['function'])(Path(request['source']).read_bytes())
    allowed = set(request['pinned']) | {Path(__file__).resolve().relative_to(ROOT).as_posix()}
    for name, loaded in list(sys.modules.items()):
        file = Path(getattr(loaded, '__file__', None) or sys.executable).resolve()
        if name.split('.')[0] == 'convert' and getattr(loaded, '__file__', None) and not file.is_relative_to(reader):
            raise ValueError('rule loaded another reader: ' + name)
        if file.is_relative_to(ROOT) and not file.is_relative_to(reader) and file.relative_to(ROOT).as_posix() not in allowed:
            raise ValueError('rule loaded an unpinned module: ' + file.relative_to(ROOT).as_posix())
    print(json.dumps(result, allow_nan=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        sys.exit(type(error).__name__ + ': ' + str(error))
