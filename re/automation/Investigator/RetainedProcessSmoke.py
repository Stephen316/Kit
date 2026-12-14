import argparse
import hashlib
import hmac
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 're/automation'), str(ROOT / 'src'), str(ROOT / 'Cli')]

from Investigator.Actions import validate
from Investigator.Broker import Broker
from Investigator.Loader import Loader
from Investigator.LoaderProcessSmoke import exercise as loader_fixture
from Investigator.Retained import canonical, TARGET
from Investigator.Storage import digest, git, read, record


def child(profile, request):
    value = read(profile)
    broker = Broker(None, None, None, None, Loader(value['loader'], Path(value['directory'])))
    return broker.execute(validate(read(request)))


def exercise(directory):
    directory.mkdir(parents=True, exist_ok=False)
    loader_fixture(directory / 'Inventory')
    profile_path = directory / 'Inventory/Profile.json'
    profile = read(profile_path)
    source = directory / 'Source'
    folder = source / 're/automation/OwnerTrace'
    folder.mkdir(parents=True)
    for name in ('Host.py', 'Pe.py', 'Process.py', 'OwnerTrace.java'):
        (folder / name).write_bytes(b'independently authored source pin fixture\n')
    (folder / 'Validate.py').write_bytes(b'def validate(facts, start, end):\n    if start >= end: raise ValueError("range")\n')
    git(source, 'init', '-q')
    git(source, 'config', 'core.autocrlf', 'false')
    git(source, 'add', '.')
    git(source, '-c', 'user.name=Process', '-c', 'user.email=process@example.invalid', 'commit', '-qm', 'fixture')
    revision = git(source, 'rev-parse', 'HEAD')
    store = directory / 'Retained'
    store.mkdir()
    key = b'r' * 32
    (store / 'Receipt.key').write_bytes(key)
    target = store / 'Target.bin'
    # the fixture uses an isolated target identity override in its child only
    target.write_bytes(b'authored retained protocol fixture')
    target_digest = digest(target.read_bytes())
    binding = store / 'Binding.json'
    record(binding, dict(target=str(target), target_sha256=target_digest))
    config_path = store / 'Config.local.json'
    config = dict(schema=1, store=str(store), binding=str(binding), binding_sha256=digest(binding.read_bytes()),
                  sources={'historical_host': '0' * 64}, project_sha256='e' * 64)
    record(config_path, config)
    root = store / 'RootFixture'
    root.mkdir()
    record(root / 'Rea.local.json', dict(protocol_fixture=True))
    snapshot = dict(roots=[dict(class_name='FixtureLengthParameter', address=4096, vtable=8192)],
                    target_sha256=target_digest, source_sha256=config['sources'],
                    rea_result_sha256=digest((root / 'Rea.local.json').read_bytes()),
                    project_sha256=config['project_sha256'], binding_sha256=config['binding_sha256'])
    record(root / 'RootSnapshot.json', snapshot)
    snap_digest = digest((root / 'RootSnapshot.json').read_bytes())
    facts = dict(schema=1, provider='ghidra_direct', target_sha256=target_digest, start='1000', end='1100',
                 calls=[], indirect=[], member_access=[dict(site='1001', member_offset=88, width_bytes=8, access='read')],
                 archive_reads=[dict(site='1002', primitive='f64', width_bytes=8, member_candidates=[88, 96])],
                 numeric_predicates=[], stores=[], xrefs=[], unknowns=['static_only'])
    record(store / 'Facts.local.json', facts)
    facts_digest = digest((store / 'Facts.local.json').read_bytes())
    value = dict(target_sha256=target_digest, snapshot_sha256=snap_digest, provider='ghidra_direct',
                 profile='read_only_noanalysis_2cpu_2g', evidence_id='direct-' + facts_digest,
                 address=4096, kind='procedure', hop=1,
                 permitted_relations=['containing_procedure', 'callers', 'callees', 'data_xrefs', 'serializer_slot5'])
    handle = 'owner-' + hmac.new(key, canonical(value), hashlib.sha256).hexdigest()[:32]
    bad_class = dict(value, kind='class', address=8192, hop=2)
    bad_handle = 'owner-' + hmac.new(key, canonical(bad_class), hashlib.sha256).hexdigest()[:32]
    request = dict(op='loader_follow', handle=handle, relation='callees')
    cache_key = hashlib.sha256(canonical([target_digest, snap_digest, request])).hexdigest()
    payload = dict(target_sha256=target_digest, snapshot_sha256=snap_digest, rows=[dict(handle=bad_handle, edge='callees')])
    record(store / 'Receipt.json', dict(payload=payload, hmac_sha256=hmac.new(key, canonical(payload), hashlib.sha256).hexdigest()))
    state = dict(schema=1, config_sha256=digest(config_path.read_bytes()), snapshot_sha256=snap_digest,
                 root_id=root.name, actions=24, no_progress=0, registry={handle:value, bad_handle:bad_class},
                 dossiers={'4096':dict(file='Facts.local.json', sha256=facts_digest)},
                 cache={cache_key:dict(file='Receipt.json', sha256=digest((store / 'Receipt.json').read_bytes()))})
    record(store / 'Latest.json', dict(payload=state, hmac_sha256=hmac.new(key, canonical(state), hashlib.sha256).hexdigest()))
    budget = directory / 'Budget.json'
    record(budget, dict(attempt_ledger=dict(retained=24, total=24)))
    descriptor = directory / 'Descriptor.json'
    record(descriptor, dict(schema=1, source_root=str(source), source_revision=revision,
        source_sha256={p.name:digest(p.read_bytes()) for p in folder.iterdir()},
        budget=dict(path=str(budget), sha256=digest(budget.read_bytes()), actions=24, limit=24),
        attempts=[dict(config=str(config_path), config_sha256=digest(config_path.read_bytes()),
            state_sha256=digest((store / 'Latest.json').read_bytes()), key_sha256=digest(key), snapshot_sha256=snap_digest)]))
    profile['loader']['retained'] = dict(descriptor=str(descriptor), sha256=digest(descriptor.read_bytes()))
    record(profile_path, profile)
    request_path = directory / 'Request.json'
    command = [sys.executable, '-B', str(Path(__file__).resolve()), '--profile', str(profile_path),
               '--request', str(request_path), '--fixture-target', target_digest]
    outcomes = []

    def invoke(tool, arguments, expected=0):
        record(request_path, dict(reason='process protocol verification', action=dict(tool=tool, arguments=arguments)))
        result = subprocess.run(command, capture_output=True, timeout=120)
        if result.returncode != expected:
            raise RuntimeError('retained child status mismatch: ' + result.stderr.decode()[-1500:])
        return json.loads(result.stdout)

    baseline = {str(p):digest(p.read_bytes()) for p in store.rglob('*') if p.is_file()}
    result = invoke('loader_capability', {})
    assert result['actions'] == 24 and result['quarantined_receipts'] == 1
    assert all(row['handle'] != bad_handle for row in result['handles'])
    subject = next(row for row in result['handles'] if row['handle'] == handle)
    assert subject['subject_label'] == 'FixtureLengthParameter'
    assert subject['root_relationship'] == 'primary_vtable_slot5'
    assert subject['available_cached_operations'] == dict(loader_follow=[], loader_field_summary=list(('archive_reads','member_access','version_gates','fixups')))
    assert subject['subject_evidence_id'] == value['evidence_id']
    outcomes.append('authenticated_subject_identity_and_cached_operations')
    outcomes.append('original_budget_and_pe_class_quarantine')
    result = invoke('loader_field_summary', dict(handle=handle, facet='archive_reads'))
    assert result['rows'][0]['member_candidates'] == [88, 96] and 'site' not in result['rows'][0]
    assert result['status'] == 'authenticated_retained_facts_projection' and result['original_receipts'] == 'quarantined'
    outcomes.append('broker_cached_facts_without_receipt_relabeling')
    assert invoke('loader_follow', dict(handle=handle, relation='callees'))['reason'] == 'quarantined_pre_repair_receipt_callees'
    assert invoke('loader_follow', dict(handle=handle, relation='callers'))['reason'] == 'analysis_budget_exhausted_uncached_callers'
    outcomes.append('quarantined_and_uncached_edges_report_exact_capability')
    assert invoke('loader_query', dict(query='serialize'))['reason'] == 'original_combined_analysis_budget_exhausted'
    outcomes.append('inventory_cannot_bypass_combined_budget')
    invoke('loader_follow', dict(handle=handle, relation='shell'), 2)
    invoke('loader_follow', dict(handle='0x1000', relation='callees'), 2)
    invoke('loader_field_summary', dict(handle=handle, facet='archive_reads', command='execute'), 2)
    outcomes.append('model_addresses_selectors_and_commands_refused')
    for path in (store / 'Facts.local.json', store / 'Latest.json', root / 'RootSnapshot.json', store / 'Receipt.key', store / 'Receipt.json', folder / 'Host.py'):
        raw = path.read_bytes()
        try:
            path.write_bytes(raw + b' ')
            invoke('loader_capability', {}, 2)
        finally:
            path.write_bytes(raw)
    outcomes.append('state_key_snapshot_dossier_receipt_source_drift_refused')
    assert baseline == {str(p):digest(p.read_bytes()) for p in store.rglob('*') if p.is_file()}
    outcomes.append('retained_private_artifacts_byte_identical')
    config['sources'] = {str(p):digest(p.read_bytes()) for p in folder.iterdir()}
    record(config_path, config)
    snapshot['source_sha256'] = config['sources']
    record(root / 'RootSnapshot.json', snapshot)
    snap_digest = digest((root / 'RootSnapshot.json').read_bytes())
    value['snapshot_sha256'] = snap_digest
    handle = 'owner-' + hmac.new(key, canonical(value), hashlib.sha256).hexdigest()[:32]
    request = dict(op='loader_follow', handle=handle, relation='containing_procedure')
    cache_key = hashlib.sha256(canonical([target_digest, snap_digest, request])).hexdigest()
    payload = dict(target_sha256=target_digest, snapshot_sha256=snap_digest, op='loader_follow',
        confidence='partial', complete=False, provider='ghidra_direct', rows=[dict(handle=handle, edge='containing_procedure'),
            dict(edge='data_reference', target_relative_offset=128, selectable=False), dict(edge='future_nonselectable_shape')],
        total_candidates=3, truncated=False, unknowns=['static_only'])
    record(store / 'Receipt.json', dict(payload=payload, hmac_sha256=hmac.new(key, canonical(payload), hashlib.sha256).hexdigest()))
    state.update(config_sha256=digest(config_path.read_bytes()), snapshot_sha256=snap_digest, registry={handle:value},
        cache={cache_key:dict(file='Receipt.json', sha256=digest((store / 'Receipt.json').read_bytes()))})
    record(store / 'Latest.json', dict(payload=state, hmac_sha256=hmac.new(key, canonical(state), hashlib.sha256).hexdigest()))
    descriptor_value = read(descriptor)
    descriptor_value['attempts'][0].update(config_sha256=digest(config_path.read_bytes()),
        state_sha256=digest((store / 'Latest.json').read_bytes()), snapshot_sha256=snap_digest)
    record(descriptor, descriptor_value)
    profile['loader']['retained']['sha256'] = digest(descriptor.read_bytes())
    record(profile_path, profile)
    result = invoke('loader_follow', dict(handle=handle, relation='containing_procedure'))
    assert result['status'] == 'authenticated_retained_receipt'
    assert result['rows'][0]['subject_id'] == subject['subject_id']
    assert result['rows'][0]['subject_label'] == subject['subject_label']
    assert result['rows'][0]['available_cached_operations']['loader_follow'] == ['containing_procedure']
    assert result['rows'][1] == dict(edge='data_reference', target_relative_offset=128, selectable=False)
    assert result['omitted_rows'] == 1 and result['truncated'] is True and result['total_candidates'] == 3
    outcomes.append('nonselectable_data_reference_and_explicit_omission')
    outcomes.append('separate_repaired_protocol_fixture_retained_edge')
    broken = read(store / 'Latest.json')
    broken['payload']['actions'] = 1
    record(store / 'Latest.json', broken)
    descriptor_value['attempts'][0]['state_sha256'] = digest((store / 'Latest.json').read_bytes())
    record(descriptor, descriptor_value)
    profile['loader']['retained']['sha256'] = digest(descriptor.read_bytes())
    record(profile_path, profile)
    invoke('loader_capability', {}, 2)
    outcomes.append('repinned_forged_state_fails_independent_hmac')
    record(directory / 'Proof.json', dict(status='passed', scenarios=outcomes, model_calls=0, analyzer_launches=0,
        native_launches=0, protocol_fixture=True, original_attempt_actions=24))
    print(json.dumps(dict(status='passed', scenarios=len(outcomes))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--directory', type=Path)
    parser.add_argument('--profile', type=Path)
    parser.add_argument('--request', type=Path)
    parser.add_argument('--fixture-target')
    args = parser.parse_args()
    try:
        if args.directory:
            exercise(args.directory.resolve())
        else:
            if args.fixture_target:
                import Investigator.Retained as retained_module
                retained_module.TARGET = args.fixture_target
            print(json.dumps(child(args.profile, args.request)))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps(dict(status='refused', error_class=type(error).__name__)))
        raise SystemExit(2)
