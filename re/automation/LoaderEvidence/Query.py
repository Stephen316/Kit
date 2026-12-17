import argparse
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
import uuid
from pathlib import Path

from Identity import canonical, digest_file, local_path, verify_identity


QUERIES = {
    'read-object': ('procedures', 'ReadObject'),
    'read-class': ('procedures', 'ReadClass'),
    'serialize': ('procedures', 'Serialize'),
    'resolved-features': ('strings', 'Config-0-ResolvedFeatures'),
}


def signature(payload, key):
    return hmac.new(key, canonical(payload), hashlib.sha256).hexdigest()


def execute(config, config_digest, query):
    target, node = verify_identity(config)
    store = local_path(config['store'], directory=True)
    key = local_path(str(store / 'Receipt.key')).read_bytes()
    if len(key) != 32:
        raise ValueError('receipt_key_invalid')
    snapshot = store / 'Loader.snapshot'
    latest = store / 'Latest.json'
    if latest.exists():
        prior = json.loads(local_path(str(latest)).read_text(encoding='utf-8'))
        if not hmac.compare_digest(prior['hmac_sha256'], signature(prior['payload'], key)):
            raise ValueError('receipt_authentication_failed')
        if prior['payload']['binding_sha256'] != config_digest:
            raise ValueError('receipt_binding_mismatch')
        if digest_file(local_path(str(snapshot))) != prior['payload']['snapshot_sha256']:
            raise ValueError('stale_snapshot')
    elif snapshot.exists():
        raise ValueError('unowned_snapshot')
    run = store / ('Query' + uuid.uuid4().hex)
    run.mkdir()
    kind, pattern = QUERIES[query]
    command = [str(node), str(Path(config['rea']) / 'scripts/rea.mjs'), 'search', str(target), pattern,
               '--kind', kind, '--mode', 'literal', '--provider', 'ghidra', '--snapshot', str(snapshot),
               '--format', 'json', '--full-output']
    environment = {name: os.environ[name] for name in
                   ('SystemRoot', 'WINDIR', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'PROGRAMDATA')
                   if name in os.environ}
    environment.update(JAVA_HOME=config['java'], GHIDRA_INSTALL_DIR=config['ghidra'],
                       TEMP=str(run), TMP=str(run),
                       PATH=os.pathsep.join((str(Path(config['java']) / 'bin'), str(node.parent),
                                             str(Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32'))))
    output = run / 'Result.local.json'
    with output.open('xb') as stdout, (run / 'Error.local.txt').open('xb') as stderr:
        result = subprocess.run(command, cwd=run, env=environment, stdin=subprocess.DEVNULL,
                                stdout=stdout, stderr=stderr, timeout=900, check=False)
    verify_identity(config)
    if result.returncode:
        raise ValueError('provider_process_failed')
    envelope = json.loads(output.read_text(encoding='utf-8-sig'))
    if envelope.get('ok') is not True:
        raise ValueError('provider_query_failed')
    evidence = envelope['data']
    if evidence['operation'] != 'search_' + kind or evidence['parameters'] != {
        'pattern': pattern, 'mode': 'literal', 'case_sensitive': False
    }:
        raise ValueError('evidence_query_mismatch')
    if evidence['subject']['digest']['sha256'] != config['target_sha256']:
        raise ValueError('evidence_target_mismatch')
    if evidence['provider']['id'] != 'ghidra' or evidence['provider']['version'] != '12.1.2':
        raise ValueError('evidence_provider_mismatch')
    identifier = evidence['evidence_id']
    if not re.fullmatch(r'ev_[0-9a-f]{64}', identifier):
        raise ValueError('evidence_identifier_invalid')
    normalized = evidence['normalized_result']
    if not isinstance(normalized, list):
        raise ValueError('query_shape_changed')
    addresses = []
    for match in normalized:
        address = match['address']
        if not isinstance(address, str) or not re.fullmatch(r'0x[0-9a-f]{1,16}', address):
            raise ValueError('query_address_invalid')
        addresses.append(address)
    retained_snapshot = run / 'Snapshot.local.json'
    with retained_snapshot.open('xb') as stream:
        stream.write(local_path(str(snapshot)).read_bytes())
    payload = {
        'schema': 1, 'status': 'static_query_observed', 'query': query, 'run_id': run.name,
        'binding_sha256': config_digest, 'target_sha256': config['target_sha256'],
        'target_version': config['target_version'], 'rea_version': '6.7.0', 'ghidra_version': '12.1.2',
        'evidence_id': identifier, 'match_count': len(normalized), 'addresses': addresses,
        'raw_result_sha256': digest_file(output), 'snapshot_sha256': digest_file(retained_snapshot),
        'unknowns': ['field_semantics_unproven', 'runtime_path_untraced', 'defined_inventory_only',
                     'rea_database_ephemeral', 'cad_acceptance_unmeasured'],
    }
    receipt = {'payload': payload, 'hmac_sha256': signature(payload, key)}
    with (run / 'Receipt.json').open('x', encoding='utf-8') as stream:
        json.dump(receipt, stream, indent=2)
    temporary = store / ('Latest' + uuid.uuid4().hex + '.json')
    with temporary.open('x', encoding='utf-8') as stream:
        json.dump(receipt, stream, indent=2)
    os.replace(temporary, latest)
    return receipt


def main():
    parser = argparse.ArgumentParser(description='Fixed local loader queries with sanitized authenticated receipts')
    parser.add_argument('--binding', required=True)
    parser.add_argument('--binding-sha256', required=True)
    parser.add_argument('--query', required=True, choices=QUERIES)
    args = parser.parse_args()
    try:
        binding = local_path(args.binding)
        if digest_file(binding) != args.binding_sha256:
            raise ValueError('stale_binding')
        config = json.loads(binding.read_text(encoding='utf-8'))
        if config.get('schema') != 1:
            raise ValueError('binding_schema_refused')
        if sys.platform != 'win32':
            raise ValueError('windows_required')
        import msvcrt

        store = local_path(config['store'], directory=True)
        lock = store / 'Query.lock'
        if os.path.lexists(lock):
            local_path(str(lock))
        with lock.open('a+b') as stream:
            stream.seek(0)
            if not stream.read(1):
                stream.write(b'0')
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            receipt = execute(config, args.binding_sha256, args.query)
            print(json.dumps(receipt))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print(json.dumps({'status': 'refused', 'reason': 'local_binding_or_provider_check_failed'}))
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
