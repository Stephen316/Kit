# SPDX-License-Identifier: MIT
"""Prepare a read-only refill handoff while retaining parked cohort holds."""
import json
from hashlib import sha256
from pathlib import Path

from InferenceGrid.Authoring.EvidenceRefill import NextGrid, PendingHolds, Plan
from InferenceGrid.FeatureCatalogue import ReadCatalogue


def Handoff(status_path, status_sha256, queue_path, queue_sha256, catalogue_path, catalogue_sha256):
    paths = [Path(status_path), Path(queue_path), Path(catalogue_path)]
    raw = [p.read_bytes() for p in paths]
    if [sha256(b).hexdigest() for b in raw] != [status_sha256, queue_sha256, catalogue_sha256]:
        raise ValueError('handoff inputs changed')
    state, queue = map(json.loads, raw[:2])
    entries = state['cohorts']
    if state['source_pin'] != state['refill_evidence']['source_revision']:
        raise ValueError('refill source changed')
    parked = PendingHolds(entries)
    for name, features in state.get('retained_feature_holds', {}).items():
        parked[name] = sorted(set(parked.get(name, [])) | set(features))
    held_features = {f for features in parked.values() for f in features}
    selection = NextGrid(ReadCatalogue(paths[2], None), state['source_pin'], entries,
                         set(queue['all_reserved_ids']), {'P05', 'revolve-cut'}, held_features)
    if any(c['feature'] in held_features for c in selection['cases']):
        raise ValueError('refill selected parked feature')
    for entry in entries:
        Plan(entry)
    if any(p.read_bytes() != b for p, b in zip(paths, raw, strict=True)):
        raise ValueError('handoff inputs changed during planning')
    return dict(status='ready_for_supervisor' if selection['cases'] else 'held',
                snapshot_sha256=status_sha256, queue_sha256=queue_sha256,
                catalogue_sha256=catalogue_sha256, source_revision=state['source_pin'],
                retained_feature_holds=parked, selection=selection,
                capture_authorized=False, launch_authorized=False,
                note='supervisor must revalidate current state and all owner, pause, budget and admission controls')
