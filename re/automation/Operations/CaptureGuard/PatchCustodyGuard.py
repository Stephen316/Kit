import hashlib
import pathlib
import sys


def PatchCustodyGuard(raw, expected_sha256):
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError('guard source differs from reviewed input')
    source = raw.decode('utf-8').replace('\r\n', '\n')
    patches = [
        ('from ParallelHost import ParallelHost\n',
         'from ParallelHost import ParallelHost\nfrom CustodyGuard import CustodyGuard\nfrom RecoveryHook import RecoveryHook\nimport uuid\n'),
        ('def verify(entry, adopt=False):\n',
         "custody=CustodyGuard(guard/'Custody'/uuid.uuid4().hex,home,processes,commit_root=guard)\n"
         "recovery_hook=RecoveryHook(guard/'RecoveryService.json',custody)\n"
         'def verify(entry, adopt=False):\n'),
        ('def prepare_next(total_completed):\n',
         'def prepare_next(total_completed):\n    if not custody.can_admit():\n        return False\n'),
        ('def launch(entry):\n',
         'def launch(entry):\n    if not custody.can_admit():\n        return False\n'),
        ('        host_policy.observe(entries)\n        total=', '        total='),
        ("        if (guard/'Stop.json').exists():\n",
         "        recovery_hook.tick(state)\n"
         "        if custody.safe_tick(state,len(children)):\n"
         "            save()\n            time.sleep(.2)\n            continue\n"
         "        host_policy=ParallelHost(deployment['generated_host_policy'],guard)\n"
         "        host_policy.observe(entries)\n"
         "        if (guard/'Stop.json').exists():\n"),
        ('finally:\n    save()\n', 'finally:\n    custody.close()\n    save()\n'),
    ]
    for before, after in patches:
        if source.count(before) != 1:
            raise ValueError('custody patch anchor absent or ambiguous: ' + before.splitlines()[0])
        source = source.replace(before, after)
    compile(source, 'GuardCombined.py', 'exec')
    return source.encode()


if __name__ == '__main__':
    raw = pathlib.Path(sys.argv[1]).read_bytes()
    patched = PatchCustodyGuard(raw, sys.argv[2])
    with pathlib.Path(sys.argv[3]).open('xb') as output:
        output.write(patched)
