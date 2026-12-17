# SPDX-License-Identifier: MIT
"""Freeze an extrusion candidate and its two disjoint planned native controls."""
import json
import os
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2])]
from CaseEvidence import ControlTokens
from Records import digest


def Freeze(path, batch, recipe, exclusion_tokens, source_pins, *, resume=False):
    """Write once before capture; caller owns the exposure snapshot and native admission."""
    path = Path(path)
    if (path.exists() and not resume) or path.is_symlink() or path.parent.resolve(strict=True) != path.parent.absolute():
        raise ValueError("reservation destination already exists or is redirected")
    if not isinstance(exclusion_tokens, (set, frozenset)) or not exclusion_tokens:
        raise ValueError("complete frozen exposure tokens required")
    if any(not isinstance(token, str) or not token for token in exclusion_tokens):
        raise ValueError("invalid exposure token")
    if not isinstance(source_pins, dict) or not source_pins or any(
            not isinstance(k, str) or not k or not isinstance(v, str) or len(v) != 64
            or any(c not in '0123456789abcdef' for c in v) for k, v in source_pins.items()):
        raise ValueError("source pins required")
    models = [m for m in batch['extrusions']['models'] if m['recipe'] == recipe
              and m['status'] == 'retained_candidate']
    if len(models) != 1:
        raise ValueError("unique retained candidate required")
    model = models[0]
    cases = batch['experiments'][recipe]['cases']
    if len(cases) != 2:
        raise ValueError("two compiled cases required")
    used = set(exclusion_tokens)
    for item in cases:
        case = item['selection']['case']
        if case['recipe'] != recipe or not item.get('capture_plan_digest'):
            raise ValueError("invalid compiled capture case")
        tokens = ControlTokens(case)
        if set(item['tokens']) != tokens or not used.isdisjoint(tokens):
            raise ValueError("case tokens changed or overlap exposure")
        used.update(tokens)
    pins = {k: batch[k] for k in ('revision', 'baseline', 'snapshot', 'capture_revision', 'plans_sha256')}
    pins['build'] = batch['extrusions']['build']
    if any(not isinstance(v, str) or not v for v in pins.values()):
        raise ValueError("incomplete source or build pins")
    intent = dict(schema=1, model=model, model_sha256=digest(model), recipe=recipe,
                  pins=pins, source_pins=source_pins, exclusion_tokens=sorted(exclusion_tokens), cases=cases,
                  capture_authorized=False, qualification='not_established')
    raw = (json.dumps(intent, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    if resume and path.exists():
        if not path.is_file() or path.read_bytes()!=raw:
            raise ValueError("conflicting extrusion intent")
        return dict(path=str(path), sha256=sha256(raw).hexdigest(),
                    model_sha256=intent["model_sha256"], resumed=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return dict(path=str(path), sha256=sha256(raw).hexdigest(), model_sha256=intent['model_sha256'])
