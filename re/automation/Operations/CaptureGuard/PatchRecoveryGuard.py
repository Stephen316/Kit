import hashlib


def PatchRecoveryGuard(raw, expected_sha256):
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError('guard source differs from reviewed recovery patch input')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    before = 'host_policy.observe(entries)'
    after = "host_policy.observe(entries,free_memory_bytes=int(next(iter(wmi.ExecQuery('SELECT FreePhysicalMemory FROM Win32_OperatingSystem'))).FreePhysicalMemory)*1024,budget=deployment['memory_admission'])"
    if source.count(before) != 2:
        raise ValueError('recovery memory patch requires both exact observation boundaries')
    source = source.replace(before, after)
    compile(source, 'GuardCombined.py', 'exec')
    return source.encode()
