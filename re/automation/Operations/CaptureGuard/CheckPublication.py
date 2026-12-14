import ast
import datetime
import json
import pathlib
import queue
import threading
import subprocess
import sys
import tempfile
import time

import win32con
import win32file

from PublishStatus import PublishStatus


if len(sys.argv) > 1 and sys.argv[1] == 'writer':
    path = pathlib.Path(sys.argv[2])
    for index in range(3):
        result = PublishStatus(path, {'sequence': index + 1})
        print(json.dumps({'sequence': index + 1, 'published': result}), flush=True)
        time.sleep(.3)
    raise SystemExit(0)

guard = pathlib.Path('D:/Cg27A/RuntimeGuard')
adoption_path = guard / 'Run07.Adoption.json'
original = pathlib.Path(json.loads(adoption_path.read_bytes())['backup']) / 'GuardCombined.py' if adoption_path.exists() else guard / 'GuardCombined.py'
source = original.read_text()
save = next(item for item in ast.parse(source).body if isinstance(item, ast.FunctionDef) and item.name == 'save')
with tempfile.TemporaryDirectory(prefix='KitGuardPublication') as directory:
    path = pathlib.Path(directory) / 'Status.json'
    path.write_text('{"sequence": 0}')
    scope = {'state': {'status': 'running'}, 'now': lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(), 'status_path': path, 'json': json}
    exec(compile(ast.Module(body=[save], type_ignores=[]), '<original-save>', 'exec'), scope)
    handle = win32file.CreateFile(str(path), win32con.GENERIC_READ, win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE, None, win32con.OPEN_EXISTING, 0, None)
    child = None
    reader = None
    try:
        try:
            try:
                scope['save']()
            except PermissionError as error:
                old_error = {'type': type(error).__name__, 'errno': error.errno, 'winerror': getattr(error, 'winerror', None), 'repr': repr(error)}
            else:
                raise AssertionError('original publication unexpectedly replaced a protected reader')
            deadline = time.monotonic() + 12.6
            child = subprocess.Popen([sys.executable, '-B', __file__, 'writer', str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            first = queue.Queue()
            reader = threading.Thread(target=lambda: first.put(child.stdout.readline()), daemon=True)
            reader.start()
            first_line = first.get(timeout=max(0, deadline - time.monotonic()))
            assert first_line, 'writer exited without publishing a result'
            assert json.loads(first_line)['published'] is False, first_line
            assert child.poll() is None, 'writer exited while the reader held the destination'
            assert json.loads(path.read_bytes()) == {'sequence': 0}, 'reader did not retain the old published snapshot'
        finally:
            handle.Close()
        output, errors = child.communicate(timeout=max(0, deadline - time.monotonic()))
    finally:
        if child is not None:
            if child.poll() is None:
                child.kill()
            if reader is not None:
                reader.join(timeout=2)
            child.communicate()
    assert child.returncode == 0, (output, errors)
    rows = [json.loads(first_line)] + [json.loads(line) for line in output.splitlines()]
    assert rows[0]['published'] is False, rows
    assert rows[-1]['published'] is True, rows
    assert json.loads(path.read_bytes()) == {'sequence': 3}, (output, errors)
    assert 'status_publication_busy' in errors, errors
    print(json.dumps({'original_error': old_error, 'writer_survived_held_reader': True, 'old_snapshot_retained': True, 'publication_recovered': True, 'writer_exit': child.returncode, 'results': rows, 'stderr': errors}, indent=2))
