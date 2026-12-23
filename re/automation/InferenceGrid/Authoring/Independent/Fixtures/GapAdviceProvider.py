# SPDX-License-Identifier: MIT
"""Fixed synthetic response process; never invokes a model or provider."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

packet = json.loads(os.environ['GAP_ADVICE_PACKET'])
mode = sys.argv[1]
if mode == 'wait':
    Path(sys.argv[2]).write_text('ready', encoding='ascii')
    time.sleep(2)
if mode == 'timeout':
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(str(child.pid), encoding='ascii')
    time.sleep(60)
if mode == 'unavailable':
    sys.exit(7)
if mode == 'malformed':
    print('{')
    sys.exit(0)
if mode == 'oversized':
    print('x' * 16384)
    sys.exit(0)
answer = {'choice': packet['options'][0], 'evidence_ids': ['E0', 'E1']}
if mode == 'abstain':
    answer = {'choice': 'abstain', 'evidence_ids': []}
elif mode == 'extra':
    answer['extra'] = True
elif mode == 'unlisted':
    answer['choice'] = 'not-listed'
elif mode == 'uncited':
    answer['evidence_ids'] = []
elif mode == 'nonexistent':
    answer['evidence_ids'] = ['E0', 'E999']
elif mode == 'miscited':
    answer['evidence_ids'] = ['E0', 'E2']
elif mode == 'contradictory':
    answer = {'choice': packet['options'][1], 'evidence_ids': ['E0', 'E2']}
print(json.dumps(answer))
