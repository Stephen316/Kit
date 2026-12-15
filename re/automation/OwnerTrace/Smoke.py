import argparse
import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description='Real local owner-trace process proof; no native CAD or model calls')
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--config-sha256', required=True)
    parser.add_argument('--proof', required=True, type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_bytes())
    assert digest(args.config) == args.config_sha256
    store = Path(config['store'])
    state = json.loads((store / 'Latest.json').read_bytes())['payload']
    key = (store / 'Receipt.key').read_bytes()
    scenarios = []

    def invoke(request, path=args.config, expected=args.config_sha256, success=True):
        proc = subprocess.run([sys.executable, str(Path(__file__).with_name('Host.py')), '--config', str(path),
                               '--config-sha256', expected], input=canonical(request), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=300, check=False)
        assert proc.returncode == (0 if success else 2), 'unexpected_host_exit'
        result = json.loads(proc.stdout)
        if success:
            assert hmac.compare_digest(result['hmac_sha256'], hmac.new(key, canonical(result['payload']), hashlib.sha256).hexdigest())
            assert result['payload']['confidence'] == 'partial'
        else:
            assert result['status'] == 'refused'
        return result

    def reject(name, request, changes=None, tamper=False, stale=False):
        if changes is None and not tamper and not stale:
            invoke(request, success=False)
        else:
            directory = Path(tempfile.mkdtemp(prefix='KitOwnerRefusal'))
            altered = json.loads(canonical(config))
            altered['store'] = str(directory)
            path = directory / 'Config.local.json'
            path.write_bytes(canonical(altered))
            (directory / 'Receipt.key').write_bytes(key)
            clone = json.loads((store / 'Latest.json').read_bytes())['payload']
            clone['config_sha256'] = digest(path)
            clone['cache'] = {}
            clone['dossiers'] = {}
            if changes:
                clone.update(changes)
            signature = hmac.new(key, canonical(clone), hashlib.sha256).hexdigest()
            if tamper:
                clone['actions'] += 1
            (directory / 'Latest.json').write_bytes(canonical(dict(payload=clone, hmac_sha256=signature)))
            invoke(request, path, '0' * 64 if stale else digest(path), success=False)
        scenarios.append(dict(name=name, status='passed'))

    roots = {v['class_name']: handle for handle, v in state['registry'].items() if v['kind'] == 'class'}
    root = roots['moLengthParameter_c']
    base = dict(op='loader_follow', handle=root, relation='serializer_slot5')
    reject('unknown_handle', dict(base, handle='owner-' + '0' * 32))
    reject('model_address_refused', dict(base, address='0x1234'))
    reject('model_relation_refused', dict(base, relation='shell'))
    reject('tampered_state', base, tamper=True)
    reject('stale_config', base, stale=True)
    reject('persistent_action_budget', base, changes=dict(actions=24))
    reject('persistent_no_progress_stop', base, changes=dict(no_progress=3))
    registry = json.loads(canonical(state['registry']))
    registry[root]['hop'] = 3
    reject('persistent_hop_budget', base, changes=dict(registry=registry))
    reject('class_summary_scope', dict(op='loader_field_summary',handle=root,facet='member_access'))
    selected = {}
    for name in ('moExtrusion_c', 'moEndSpec_c', 'moDisplayDistanceDim_c', 'moLengthParameter_c'):
        result = invoke(dict(base, handle=roots[name]))
        selected[name] = result['payload']['rows'][0]['handle']
    for name in ('moExtrusion_c', 'moEndSpec_c', 'moDisplayDistanceDim_c', 'moLengthParameter_c'):
        request = dict(op='loader_field_summary', handle=selected[name], facet='member_access')
        result = invoke(request)
        payload = result['payload']
        assert payload['rows'], 'real_current_procedure_has_no_member_evidence'
        assert payload['provider'] == 'ghidra_direct'
        assert len(payload['rows']) <= 64
        scenarios.append(dict(name='current_' + name, status='passed', evidence_id=payload['evidence_id'],
                              rows=payload['rows'], total_candidates=payload['total_candidates'], truncated=payload['truncated']))
        if name == 'moLengthParameter_c':
            assert invoke(request) == result, 'dedup_receipt_changed'
            scenarios.append(dict(name='immutable_dedup_receipt', status='passed'))
            reads = invoke(dict(request, facet='archive_reads'))
            assert reads['payload']['rows'], 'real_current_procedure_has_no_archive_reads'
            scenarios.append(dict(name='current_archive_reads', status='passed', evidence=reads['payload']))
    reject('persistent_procedure_budget', dict(op='loader_field_summary',handle=selected['moLengthParameter_c'],facet='fixups'),
           changes=dict(procedures=list(range(12))))
    edges = invoke(dict(op='loader_follow', handle=selected['moEndSpec_c'], relation='callees'))
    scenarios.append(dict(name='current_returned_edges', status='passed', evidence=edges['payload']))
    final = json.loads((store / 'Latest.json').read_bytes())['payload']
    assert final['actions'] <= 24 and len(final['procedures']) <= 12
    assert max(v['hop'] for v in final['registry'].values()) <= 3
    proof = dict(schema=1, status='passed', scenarios=scenarios, actions=final['actions'],
                 distinct_procedures=len(final['procedures']), snapshot_sha256=final['snapshot_sha256'],
                 source_sha256={p.name:digest(p) for p in Path(__file__).parent.iterdir() if p.suffix in ('.py','.java')},
                 target_sha256='2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99',
                 unknowns=['owner_reference_chain_unjoined', 'runtime_untraced', 'withheld_controls_not_read',
                           'decoder_rule_not_qualified', 'cad_acceptance_unmeasured'])
    with args.proof.open('xb') as stream:
        stream.write(canonical(proof))
    print(json.dumps(dict(status='passed', scenarios=len(scenarios), proof_sha256=digest(args.proof),
                          actions=final['actions'], distinct_procedures=len(final['procedures']))))


if __name__ == '__main__':
    main()
