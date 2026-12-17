import ctypes
import datetime
import json
import os
import pathlib


def ProcessCreation(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x1000, False, int(pid))
    if not handle:
        return None
    try:
        code = ctypes.c_ulong()
        if not kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code)) or code.value != 259:
            return None
        times = [ctypes.c_ulonglong() for _ in range(4)]
        if not kernel.GetProcessTimes(ctypes.c_void_p(handle), *[ctypes.byref(value) for value in times]):
            return None
        return times[0].value
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


def CimFiletime(value):
    try:
        local = datetime.datetime.strptime(str(value)[:21], '%Y%m%d%H%M%S.%f')
        offset = int(str(value)[21:25])
    except ValueError:
        return None
    return (local - datetime.timedelta(minutes=offset) - datetime.datetime(1601, 1, 1)) // datetime.timedelta(microseconds=1) * 10


def safe_path(path):
    path = pathlib.Path(path).absolute()
    if any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise ValueError('custody path is redirected')
    return path


def read(path):
    path = safe_path(path)
    if path.stat().st_size > 65536:
        raise ValueError('custody message too large')
    return json.loads(path.read_bytes())


def publish(path, value):
    path = safe_path(path)
    payload = json.dumps(value, sort_keys=True, indent=2).encode()
    temporary = path.with_suffix('.next')
    with temporary.open('xb') as output:
        output.write(payload)
        output.flush()
        os.fsync(output.fileno())
    temporary.rename(path)
