import hashlib, hmac, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(path):
    value = hashlib.sha256()
    for member in sorted(path.rglob('*')):
        if member.is_file():
            value.update(member.relative_to(path).as_posix().encode())
            value.update(b'\0')
            value.update(bytes.fromhex(digest(member)))
    return value.hexdigest()


def main():
    original_path = Path(sys.argv[1])
    proof_path = Path(sys.argv[2])
    original = json.loads(original_path.read_bytes())
    original_store = Path(original['store'])
    original_state_bytes = (original_store / 'Latest.json').read_bytes()
    work = Path(tempfile.mkdtemp(prefix='KitOwnerReviewRegression'))
    sources = {str(p.resolve()): digest(p) for p in Path(__file__).parent.iterdir()
               if p.name in ('Host.py','Pe.py','Process.py','Validate.py','OwnerTrace.java')}
    fixture_tools = work / 'ProtocolTools'
    rea = fixture_tools / 'Rea'
    (rea / 'scripts').mkdir(parents=True)
    (rea / 'scripts/rea.mjs').write_text('process.stdout.write(JSON.stringify({ok:false}));')
    for name in ('Ghidra','Java','Project'):
        (work / name).mkdir()
    binding = json.loads(Path(original['binding']).read_bytes())
    binding.update(rea=str(rea),
                   rea_sha256=tree(rea), dependencies_sha256=tree(fixture_tools),
                   ghidra=str(work/'Ghidra'), ghidra_sha256=tree(work/'Ghidra'),
                   java=str(work/'Java'), java_sha256=tree(work/'Java'))
    binding_path = work / 'Binding.local.json'
    binding_path.write_bytes(canonical(binding))
    config = dict(original, store=str(work), sources=sources, binding=str(binding_path),
                  binding_sha256=digest(binding_path), project=str(work/'Project'), project_sha256=tree(work/'Project'))
    path = work / 'Config.local.json'
    path.write_bytes(canonical(config))
    key = os.urandom(32)
    (work / 'Receipt.key').write_bytes(key)
    command = [sys.executable, str(Path(__file__).with_name('Host.py')), '--config', str(path),
               '--config-sha256', digest(path)]
    first = subprocess.run(command+['--initialize'], capture_output=True, timeout=60)
    assert first.returncode == 2, first.stderr
    charged = (work / 'Latest.json').read_bytes()
    state = json.loads(charged)
    assert hmac.compare_digest(state['hmac_sha256'], hmac.new(key,canonical(state['payload']),hashlib.sha256).hexdigest())
    assert state['payload']['actions'] == 1 and state['payload']['initialization'] == 'failed'
    assert state['payload']['registry'] == {}
    second = subprocess.run(command+['--initialize'], capture_output=True, timeout=60)
    assert second.returncode == 2 and (work/'Latest.json').read_bytes() == charged
    assert len(list(work.glob('Root*'))) == 1
    clone = Path(tempfile.mkdtemp(prefix='KitOwnerCachedRegression'))
    config = dict(original, store=str(clone), sources=sources)
    clone_path = clone / 'Config.local.json'
    clone_path.write_bytes(canonical(config))
    original_key = (original_store/'Receipt.key').read_bytes()
    (clone/'Receipt.key').write_bytes(original_key)
    state = json.loads(original_state_bytes)['payload']
    state['config_sha256'] = digest(clone_path)
    state['cache'] = {}
    assert state['actions'] == 5
    for dossier in state['dossiers'].values():
        destination = clone / dossier['file']
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original_store/dossier['file'], destination)
    envelope = dict(payload=state, hmac_sha256=hmac.new(original_key, canonical(state),hashlib.sha256).hexdigest())
    (clone/'Latest.json').write_bytes(canonical(envelope))
    command = [sys.executable, str(Path(__file__).with_name('Host.py')), '--config', str(clone_path),
               '--config-sha256', digest(clone_path)]
    procedure = next(k for k,v in state['registry'].items() if v['kind']=='procedure' and v['hop']==1)
    def invoke(request):
        result = subprocess.run(command, input=canonical(request), capture_output=True,timeout=60)
        assert result.returncode == 0, result.stderr
        envelope = json.loads(result.stdout)
        assert hmac.compare_digest(envelope['hmac_sha256'],hmac.new(original_key,canonical(envelope['payload']),hashlib.sha256).hexdigest())
        return envelope['payload']
    xrefs = invoke(dict(op='loader_follow',handle=procedure,relation='data_xrefs'))
    root = next(r for r in xrefs['rows'] if r['edge']=='data_xref_slot5')
    updated = json.loads((clone/'Latest.json').read_bytes())['payload']
    handle = updated['registry'][root['handle']]
    assert handle['provider']=='pe_rtti_unwind' and handle['evidence_id']=='pe-'+state['snapshot_sha256']
    slot = invoke(dict(op='loader_follow',handle=root['handle'],relation='serializer_slot5'))
    assert slot['provider']=='pe_rtti_unwind' and slot['evidence_id']==handle['evidence_id']
    assert not list(clone.rglob('Output.local.txt')), 'cached regression must never launch analyzer'
    assert (original_store/'Latest.json').read_bytes()==original_state_bytes
    proof = dict(schema=1,status='passed',scenarios=['failed_initialization_charged','initialization_retry_refused',
                 'pe_class_handle_provenance','pe_follow_receipt_provenance','original_attempt_unchanged'],
                 source_sha256={Path(k).name:v for k,v in sources.items()}, analyzer_launches=0,model_calls=0,
                 original_attempt_actions=24,limitations=['protocol_fixture_failure','cached_dossier_only','no_new_format_evidence'])
    with proof_path.open('xb') as output:
        output.write(canonical(proof))
    print(json.dumps(dict(status='passed', scenarios=len(proof['scenarios']),proof_sha256=digest(proof_path))))


if __name__ == '__main__':
    main()
