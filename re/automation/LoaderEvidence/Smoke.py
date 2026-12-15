import argparse
import hashlib
import hmac
import json
import msvcrt
import subprocess
import sys
import uuid
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description='Operator-only real loader process acceptance and receipt verification')
    parser.add_argument('--binding', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.binding.read_bytes())
    store = Path(config['store'])
    key = (store / 'Receipt.key').read_bytes()
    initial = json.loads(args.receipt.read_bytes())
    expected = hmac.new(key, canonical(initial['payload']), hashlib.sha256).hexdigest()
    assert hmac.compare_digest(initial['hmac_sha256'], expected)
    assert initial['payload']['binding_sha256'] == digest(args.binding)
    assert initial['payload']['target_sha256'] == digest(Path(config['target']))
    run = store / initial['payload']['run_id']
    assert initial['payload']['raw_result_sha256'] == digest(run / 'Result.local.json')
    assert initial['payload']['snapshot_sha256'] == digest(store / 'Loader.snapshot')
    assert initial['payload']['snapshot_sha256'] == digest(run / 'Snapshot.local.json')
    outcomes = ['independent_hmac_target_raw_snapshot_verification']
    script = Path(__file__).with_name('Query.py')
    probe_root = store / ('Smoke' + uuid.uuid4().hex)
    probe_root.mkdir()

    def invoke(binding, binding_hash, query, expected_code):
        result = subprocess.run([sys.executable, str(script), '--binding', str(binding),
                                 '--binding-sha256', binding_hash, '--query', query],
                                capture_output=True, text=True, timeout=1000, check=False)
        assert result.returncode == expected_code
        if expected_code == 0:
            receipt = json.loads(result.stdout)
            assert hmac.compare_digest(receipt['hmac_sha256'], hmac.new(
                key, canonical(receipt['payload']), hashlib.sha256).hexdigest())
            return receipt['payload']
        if query in ('read-object', 'read-class'):
            assert json.loads(result.stdout)['status'] == 'refused'
            assert config['target'] not in result.stdout
        return None

    invoke(args.binding, '0' * 64, 'read-object', 2)
    outcomes.append('stale_binding_refused')
    for field in ('target_sha256', 'node_sha256', 'dependencies_sha256'):
        changed = dict(config)
        changed[field] = '0' * 64
        binding = probe_root / ('Smoke' + field + '.json')
        with binding.open('x') as stream:
            json.dump(changed, stream)
        before = {path.name for path in store.glob('Query*') if path.is_dir()}
        invoke(binding, digest(binding), 'read-object', 2)
        assert before == {path.name for path in store.glob('Query*') if path.is_dir()}
        outcomes.append(field + '_refused_before_provider')
    for name in ('Loader.snapshot', 'Latest.json'):
        path = store / name
        retained = path.read_bytes()
        try:
            if name == 'Latest.json':
                changed = json.loads(retained)
                changed['payload']['match_count'] = 999
                path.write_bytes(canonical(changed))
            else:
                path.write_bytes(retained + b'\n')
            invoke(args.binding, digest(args.binding), 'read-object', 2)
            outcomes.append(name + '_tampering_refused')
        finally:
            path.write_bytes(retained)
    with (store / 'Query.lock').open('r+b') as stream:
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        invoke(args.binding, digest(args.binding), 'read-object', 2)
    outcomes.append('concurrent_process_refused')
    invoke(args.binding, digest(args.binding), '../shell', 2)
    outcomes.append('unknown_query_refused')
    followup = invoke(args.binding, digest(args.binding), 'read-class', 0)
    assert initial['payload']['snapshot_sha256'] == digest(run / 'Snapshot.local.json')
    assert followup['snapshot_sha256'] == digest(store / followup['run_id'] / 'Snapshot.local.json')
    outcomes.append('real_followup_query_snapshot_continuity')
    proof = {'schema': 1, 'outcomes': outcomes, 'first_query': initial['payload'], 'followup_query': followup,
             'source_sha256': {path.name: digest(path) for path in Path(__file__).parent.glob('*.py')},
             'limitations': ['operator_controlled_local_store', 'static_queries_only', 'no_field_rule_or_cad_acceptance']}
    with args.output.open('x') as stream:
        json.dump(proof, stream, indent=2)
    print(json.dumps({'status': 'passed', 'scenarios': len(outcomes)}))


if __name__ == '__main__':
    main()
