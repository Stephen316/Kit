# SPDX-License-Identifier: MIT
"""Exercise typed-stop persistence and isolation at real process boundaries."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

import TypedStops as T


def invoke(program, store, inputs, *options):
    cmd = [sys.executable, '-B', str(program), '--store', str(store), '--limit', '20', *options, *map(str, inputs)]
    run = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(run.stdout)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--reader', default='/tmp/reader753')
    args = p.parse_args()
    sources, _ = T.discover([args.run], T.reservations())
    choices = []
    seen = set()
    for path, info in sources.items():
        if not Path(path).is_file() or not info['expected'] or info['expected'] in seen: continue
        seen.add(info['expected']); choices.append(Path(path))
        if len(choices) == 3: break
    if len(choices) < 3: raise ValueError('need three non-reserved finished source parts')
    relation = next((Path(path) for path in sources if '/P04/' in path and Path(path).is_file()), None)
    if relation is None: raise ValueError('need a non-reserved P04 relation control')
    with tempfile.TemporaryDirectory(prefix='typed-stops-check-') as temp:
        root = Path(temp); samples = root / 'samples'; samples.mkdir()
        held = root / 'held/Output'; held.mkdir(parents=True)
        (held / 'Documents.json').write_text(json.dumps({'state': 'held', 'documents': {}, 'holds': {str(choices[0]): 'prior hold'}}))
        discovered = invoke(T.__file__, root / 'discovery', [held.parent, args.run], '--reader', args.reader, '--limit', '0')
        assert discovered['discovered'] == len(sources) and discovered['attempted'] == 0 and discovered['source_holds'] == 0, discovered
        reserved_dir = root / 'HiddenCanaries'; reserved_dir.mkdir()
        reserved_file = reserved_dir / 'fixture.SLDPRT'; reserved_file.write_bytes(b'not a real part')
        alias = root / 'alias.SLDPRT'; alias.symlink_to(reserved_file)
        filtered = invoke(T.__file__, root / 'filter', [alias], '--reader', args.reader)
        assert filtered['discovered'] == 0, filtered
        observed = invoke(T.__file__, root / 'relation', [relation], '--reader', args.reader)
        relation_result = json.loads(next((root / 'relation/records').glob('*.json')).read_bytes())['result']
        stop = next(row for row in relation_result['streams'] if row.get('class') == 'moRelation_c')
        assert stop['schema'] == 1 and stop['offset'] >= stop['owners'][-1]['start'] and stop['owners'][-1]['tag_kind'] in ('definition', 'classref'), stop
        for i, source in enumerate(choices[:2]): shutil.copyfile(source, samples / f'{i}.SLDPRT')
        (samples / 'bad.SLDPRT').write_bytes(b'deliberately damaged part')
        store = root / 'cache'
        a = invoke(T.__file__, store, [samples], '--reader', args.reader)
        assert a['attempted'] == 3 and a['outcomes'].get('unclassified', 0) >= 1, a
        b = invoke(T.__file__, store, [samples], '--reader', args.reader)
        assert b['attempted'] == 0 and b['reused'] == 3, b
        damaged = next((store / 'records').glob('*.json')); damaged.write_text('{broken')
        shutil.copyfile(choices[2], samples / 'new.SLDPRT')
        c = invoke(T.__file__, store, [samples], '--reader', args.reader)
        assert c['damaged_records'] == 1 and c['attempted'] == 1 and c['reused'] == 2, c
        timeout = invoke(T.__file__, root / 'timeout', [samples / 'new.SLDPRT'], '--reader', args.reader, '--timeout', '0.000001')
        assert timeout['outcomes'].get('infrastructure') == 1, timeout
        memory = invoke(T.__file__, root / 'memory', [samples / 'new.SLDPRT'], '--reader', args.reader, '--memory-mb', '16')
        assert memory['outcomes'].get('infrastructure') == 1, memory
        restart = root / 'restart'
        cmd = [sys.executable, '-B', T.__file__, '--store', str(restart), '--reader', args.reader, '--limit', '20', str(samples)]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and proc.poll() is None:
            if list((restart / 'records').glob('*.json')): break
            time.sleep(.05)
        if proc.poll() is not None: raise AssertionError('run finished before the kill point')
        os.killpg(proc.pid, signal.SIGKILL); proc.wait()
        resumed = invoke(T.__file__, restart, [samples], '--reader', args.reader)
        assert resumed['reused'] >= 1 and resumed['attempted'] >= 1, resumed
        clone = root / 'reader'
        subprocess.run(['git', 'clone', '--shared', '--quiet', args.reader, str(clone)], check=True)
        subprocess.run(['git', '-C', str(clone), '-c', 'user.name=TypedStops check', '-c', 'user.email=check@example.invalid', 'commit', '--quiet', '--allow-empty', '-m', 'test pin'], check=True)
        revision = subprocess.check_output(['git', '-C', str(clone), 'rev-parse', 'HEAD'], text=True).strip()
        changed_reader = invoke(T.__file__, restart, [samples / 'new.SLDPRT'], '--reader', str(clone), '--revision', revision)
        assert changed_reader['attempted'] == 1 and changed_reader['reused'] == 0, changed_reader
        mirror = root / 'rule-copy'
        for rel in ('re/automation/InferenceGrid/Authoring/Independent/TypedStops.py', 're/automation/InferenceGrid/Authoring/Independent/GapRanking.py', 're/automation/Records.py', 're/automation/ReaderEvidence.py', 're/automation/Corpus.json'):
            dest = mirror / rel; dest.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(T.ROOT / rel, dest)
        (mirror / 'src').symlink_to(T.ROOT / 'src', target_is_directory=True)
        copied = mirror / 're/automation/InferenceGrid/Authoring/Independent/TypedStops.py'
        with copied.open('a') as f: f.write('\n')
        changed_rule = invoke(copied, restart, [samples / 'new.SLDPRT'], '--reader', args.reader)
        assert changed_rule['attempted'] == 1 and changed_rule['reused'] == 0, changed_rule
        print(json.dumps({'discovery': discovered, 'reserved_alias': filtered, 'relation': observed, 'initial': a, 'repeated': b, 'damaged_and_new': c, 'timeout': timeout, 'memory': memory,
                          'after_sigkill': resumed, 'changed_reader': changed_reader, 'changed_rule': changed_rule}, sort_keys=True))


if __name__ == '__main__': main()
