# SPDX-License-Identifier: MIT
"""Compare planned capture behavior across two pinned clean research checkouts."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from ProgressCapture import Read, Worktree


def Reconcile(batch_path, batch_sha256, guard_root, config_path, config_sha256,
              intent_path=None, intent_sha256=None):
    batch_path = Path(batch_path).resolve(strict=True)
    raw = batch_path.read_bytes()
    if sha256(raw).hexdigest() != batch_sha256:
        raise ValueError('challenge batch changed')
    batch = json.loads(raw)
    config = Path(config_path).resolve(strict=True)
    settings = Read(config, config_sha256)
    original = Path(guard_root).resolve(strict=True)
    capture = Path(settings['capture_root']).resolve(strict=True)
    original_revision = batch['capture_revision']
    capture_revision = settings['capture_revision']
    for root, pin in ((original, original_revision), (capture, capture_revision)):
        Worktree(root, pin)
    cases = [(recipe, case) for recipe, entry in sorted(batch['experiments'].items())
             for case in entry['cases']]
    if not cases:
        raise ValueError('no compiled cases')
    frozen_raw = None
    if intent_path is not None:
        frozen_raw = Path(intent_path).read_bytes()
        if sha256(frozen_raw).hexdigest() != intent_sha256:
            raise ValueError('frozen intent changed')
        intent = json.loads(frozen_raw)
        matching = [case for recipe, case in cases if recipe == intent['recipe']]
        if matching != intent['cases'] or intent['pins']['capture_revision'] != original_revision:
            raise ValueError('frozen cases differ from challenge batch')
        cases = [(intent['recipe'], case) for case in matching]
    replay = Path(__file__).with_name('ReplayChallenges.py')
    results = []
    for recipe, case in cases:
        item = dict(recipe=recipe, identity=case['identity'], expected=case['capture_plan_digest'])
        for name, root in (('guard', original), ('capture', capture)):
            request = json.dumps(dict(revision=original_revision, cases=[case])).encode()
            try:
                output = subprocess.run([sys.executable, '-I', '-B', str(replay)], cwd=root, input=request,
                                        capture_output=True, timeout=120, check=True)
                pins = json.loads(output.stdout)
                if len(pins) != 1:
                    raise ValueError('invalid replay result')
                item[name] = pins[0]
            except (subprocess.SubprocessError, ValueError, OSError) as exc:
                item[name] = None
                item[name+'_error'] = str(exc)[:300]
        item['compatible'] = item['expected'] == item['guard'] == item['capture'] and item['capture'] is not None
        results.append(item)
    for root, pin in ((original, original_revision), (capture, capture_revision)):
        Worktree(root, pin)
    if (batch_path.read_bytes() != raw or Read(config, config_sha256) != settings
            or (frozen_raw is not None and Path(intent_path).read_bytes() != frozen_raw)):
        raise ValueError('reconciliation input changed')
    return dict(status='plan_compatible' if all(r['compatible'] for r in results) else 'held',
                intent_sha256=intent_sha256,
                challenge_sha256=batch_sha256, config_sha256=config_sha256,
                guard_root=str(original), guard_revision=original_revision,
                capture_root=str(capture), capture_revision=capture_revision,
                replay_revision_argument=original_revision, cases=results,
                capture_authorized=False, qualification='not_established')
