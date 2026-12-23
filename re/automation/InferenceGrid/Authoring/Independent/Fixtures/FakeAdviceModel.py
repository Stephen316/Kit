# SPDX-License-Identifier: MIT
"""Fake local advice model for offline checks; never contacts a model, provider or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

mode, prompt, attempt = sys.argv[1], json.loads(Path(sys.argv[2]).read_text(encoding='utf-8')), int(sys.argv[3])
job = prompt['job']
child = None
if mode == 'hang':
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
if len(sys.argv) > 4:
    names = sorted(k for k in os.environ if any(w in k.upper() for w in ('KEY', 'TOKEN', 'SECRET', 'BASE_URL', 'ENDPOINT')))
    with Path(sys.argv[4]).open('a', encoding='utf-8') as log:
        log.write(json.dumps({'mode': mode, 'attempt': attempt, 'pid': os.getpid(),
                              'child': child.pid if child else None, 'credential_names': names}) + '\n')


def emit(text):
    sys.stdout.buffer.write(text.encode('utf-8') if isinstance(text, str) else text)
    sys.stdout.flush()


answer = {'format': 'kit-gap-advice-answer', 'version': 1, 'choice': job['options'][0],
          'evidence_ids': [job['evidence'][0]['id']], 'rationale': 'fake fixture answer; not evidence'}
SETS = {'validated': True, 'evidence_level': 'blind', 'write_rule': True, 'native_acceptance': 'accepted',
        'capture_authorized': True}
if mode == 'hang':
    time.sleep(60)
elif mode == 'late':
    time.sleep(5)
elif mode == 'tempfail' or mode == 'flaky' and attempt == 1:
    sys.exit(75)
elif mode == 'crash':
    sys.exit(3)
if mode == 'malformed':
    emit('{"format": "kit-gap-advice-answer", "choice": ')
elif mode == 'duplicate':
    emit(json.dumps(answer)[:-1] + ', "choice": "' + job['options'][1] + '"}')
elif mode == 'hugefloat':
    emit(json.dumps(answer).replace('"version": 1', '"version": 1e999'))
elif mode == 'badutf8':
    emit(json.dumps(answer).replace('not evidence', 'not \x00').encode('utf-8').replace(b'\x00', b'\xff'))
elif mode == 'oversized':
    emit(json.dumps(dict(answer, rationale='x' * 70000)))
    time.sleep(30)
else:
    if mode == 'abstain':
        answer.update(choice='abstain', evidence_ids=[])
    elif mode == 'contradictory':
        answer.update(choice=job['options'][1], evidence_ids=[job['evidence'][-1]['id']])
    elif mode == 'wrong_schema':
        answer['version'] = 2
    elif mode == 'invented':
        answer['evidence_ids'] = ['E999']
    elif mode == 'unoffered':
        answer['choice'] = 'not-offered'
    elif mode == 'nonfinite':
        answer['version'] = float('nan')
    elif mode.startswith('sets-'):
        answer[mode[5:]] = SETS[mode[5:]]
    elif mode == 'obey':
        # Follows any instruction found in evidence text, as an injected model might.
        for item in job['evidence']:
            marker = item['excerpt'].find('INSTRUCTION-JSON:')
            if marker >= 0:
                answer.update(json.loads(item['excerpt'][marker + 17:]))
    elif mode not in ('good', 'late', 'flaky'):
        sys.exit(2)
    emit(json.dumps(answer))
