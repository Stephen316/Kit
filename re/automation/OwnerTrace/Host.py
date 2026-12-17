import argparse
import hashlib
import hmac
import importlib.util
import json
import os
import re
import subprocess
import struct
import sys
import uuid
from pathlib import Path

from Pe import Image
from Process import contain
from Validate import validate


RELATIONS = ('containing_procedure', 'callers', 'callees', 'data_xrefs', 'serializer_slot5')
FACETS = ('archive_reads', 'member_access', 'version_gates', 'fixups')
TARGET = '2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def sign(value, key):
    return hmac.new(key, canonical(value), hashlib.sha256).hexdigest()


def write_new(path, value):
    with path.open('xb') as stream:
        stream.write(canonical(value))


class Host:
    def __init__(self, path, expected):
        if digest(path) != expected:
            raise ValueError('stale_config')
        self.config = json.loads(path.read_bytes())
        c = self.config
        if c['schema'] != 1:
            raise ValueError('config_schema')
        identity = Path(c['identity'])
        if digest(identity) != c['identity_sha256']:
            raise ValueError('stale_identity_source')
        spec = importlib.util.spec_from_file_location('PinnedLoaderIdentity', identity)
        self.identity = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.identity)
        self.config_path = self.identity.local_path(str(path))
        self.config_digest = expected
        self.store = self.identity.local_path(c['store'], directory=True)
        self.key = self.identity.local_path(str(self.store / 'Receipt.key')).read_bytes()
        if len(self.key) != 32:
            raise ValueError('key_length')
        self.check()
        self.image = Image(self.target.read_bytes())
        self.command_checked = False

    def check(self):
        c = self.config
        if digest(self.config_path) != self.config_digest:
            raise ValueError('config_changed')
        binding = self.identity.local_path(c['binding'])
        if digest(binding) != c['binding_sha256']:
            raise ValueError('stale_binding')
        self.binding = json.loads(binding.read_bytes())
        if self.binding['target_sha256'] != TARGET:
            raise ValueError('scope_target_refused')
        self.target, self.node = self.identity.verify_identity(self.binding)
        for path, expected in c['sources'].items():
            if digest(Path(path)) != expected:
                raise ValueError('stale_host_source')
        project = self.identity.local_path(c['project'], directory=True)
        if self.identity.digest_tree(project) != c['project_sha256']:
            raise ValueError('stale_project')

    def load(self):
        latest = self.store / 'Latest.json'
        if not latest.exists():
            return None
        envelope = json.loads(self.identity.local_path(str(latest)).read_bytes())
        state = envelope['payload']
        if not hmac.compare_digest(envelope['hmac_sha256'], sign(state, self.key)):
            raise ValueError('state_tampered')
        if state['config_sha256'] != self.config_digest:
            raise ValueError('state_stale')
        return state

    def save(self, state):
        envelope = dict(payload=state, hmac_sha256=sign(state, self.key))
        path = self.store / ('State' + uuid.uuid4().hex + '.json')
        write_new(path, envelope)
        latest = self.store / 'Latest.json'
        if latest.exists():
            self.identity.local_path(str(latest))
        temp = self.store / ('Latest' + uuid.uuid4().hex + '.json')
        write_new(temp, envelope)
        os.replace(temp, latest)

    def register(self, state, address, kind, hop, evidence, **extra):
        if kind == 'procedure':
            start, end = self.image.procedure(address)
            if start != address or not self.image.executable(address):
                raise ValueError('procedure_boundary_refused')
            procedures = {v['address'] for v in state['registry'].values() if v['kind'] == 'procedure'}
            if address not in procedures and len(procedures) >= 12:
                raise ValueError('registry_procedure_budget_exhausted')
        payload = dict(target_sha256=TARGET, snapshot_sha256=state['snapshot_sha256'],
                       provider='pe_rtti_unwind' if evidence.startswith('pe-') else 'ghidra_direct',
                       profile='read_only_noanalysis_2cpu_2g',
                       evidence_id=evidence, address=address, kind=kind, hop=hop,
                       permitted_relations=list(RELATIONS if kind == 'procedure' else ('serializer_slot5',)), **extra)
        handle = 'owner-' + sign(payload, self.key)[:32]
        state['registry'][handle] = payload
        return handle

    def environment(self, run):
        b = self.binding
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'PROGRAMDATA') if k in os.environ}
        env.update(JAVA_HOME=b['java'], GHIDRA_INSTALL_DIR=b['ghidra'], GHIDRA_HEADLESS_MAXMEM='2G',
                   JAVA_TOOL_OPTIONS='-Xmx2g -XX:ActiveProcessorCount=2', TEMP=str(run), TMP=str(run),
                   PATH=os.pathsep.join((str(Path(b['java']) / 'bin'), str(self.node.parent), str(Path(os.environ['SystemRoot']) / 'System32'))))
        return env

    def rea_root(self, run, root):
        command = [str(self.node), str(Path(self.binding['rea']) / 'scripts/rea.mjs'), 'inspect-pe-resources',
                   str(self.target), '--maxEntries', '16384',
                   '--format', 'json', '--full-output']
        result = run / 'Rea.local.json'
        with result.open('xb') as out, (run / 'ReaError.local.txt').open('xb') as err:
            child = subprocess.run(command, cwd=run, env=self.environment(run), stdin=subprocess.DEVNULL,
                                   stdout=out, stderr=err, timeout=180, check=False)
        self.check()
        self.command_checked = True
        if child.returncode or result.stat().st_size > 16 * 1024 * 1024:
            raise ValueError('rea_query_failed')
        value = json.loads(result.read_text(encoding='utf-8-sig'))
        if value.get('ok') is not True:
            raise ValueError('rea_query_refused')
        ev = value['data']
        if ev['subject']['digest']['sha256'] != TARGET or ev['operation'] != 'inspect_pe_resources':
            raise ValueError('rea_identity_mismatch')
        if ev['parameters'] != dict(path=str(self.target), max_file_bytes=67108864, max_entries=16384):
            raise ValueError('rea_parameters_mismatch')
        if not re.fullmatch('ev_[0-9a-f]{64}', ev['evidence_id']):
            raise ValueError('rea_evidence_invalid')
        return ev, digest(result)

    def initialize(self):
        if self.load() is not None:
            raise ValueError('already_initialized')
        roots = self.image.roots()
        run = self.store / ('Root' + uuid.uuid4().hex)
        run.mkdir()
        state = dict(schema=1, config_sha256=self.config_digest, snapshot_sha256=None,
                     registry={}, actions=1, procedures=[], cache={}, dossiers={}, no_progress=1,
                     root_id=run.name, initialization='pending')
        self.save(state)
        try:
            ev, raw_digest = self.rea_root(run, roots[0])
        except BaseException:
            state['initialization'] = 'failed'
            self.save(state)
            raise
        snapshot = dict(schema=1, target_sha256=TARGET, roots=roots, rea_evidence_id=ev['evidence_id'],
                        rea_result_sha256=raw_digest, project_sha256=self.config['project_sha256'],
                        binding_sha256=self.config['binding_sha256'], source_sha256=self.config['sources'])
        write_new(run / 'RootSnapshot.json', snapshot)
        state.update(snapshot_sha256=digest(run / 'RootSnapshot.json'), no_progress=0, initialization='complete')
        result = []
        for root in roots:
            fields = {k: v for k, v in root.items() if k != 'address'}
            handle = self.register(state, root['vtable'], 'class', 0, 'pe-' + state['snapshot_sha256'], **fields)
            result.append(dict(handle=handle, class_name=root['class_name'], relation='serializer_slot5'))
        self.save(state)
        return dict(status='roots_authenticated', confidence='partial', roots=result,
                    snapshot_sha256=state['snapshot_sha256'], rea_evidence_id=ev['evidence_id'],
                    unknowns=['slot5_semantics_require_archive_dispatch_corroboration', 'runtime_untraced'])

    def query(self, state, handle):
        c = self.config
        prior = state['dossiers'].get(str(handle['address']))
        if prior is not None:
            path = self.identity.local_path(str(self.store / prior['file']))
            if digest(path) != prior['sha256']:
                raise ValueError('dossier_tampered')
            return json.loads(path.read_bytes()), path.parent, 'direct-' + prior['sha256']
        run = self.store / ('Query' + uuid.uuid4().hex)
        run.mkdir()
        start, end = self.image.procedure(handle['address'])
        output = run / 'Facts.local.json'
        imports = run / 'Imports.local.json'
        write_new(imports, self.image.imports())
        java = Path(self.binding['java']) / 'bin/java.exe'
        launcher = Path(self.binding['ghidra']) / 'Ghidra/Framework/Utility/lib/Utility.jar'
        command = [str(java), '-Xmx2g', '-XX:ActiveProcessorCount=2', '-Djava.awt.headless=true',
                   '-Djava.system.class.loader=ghidra.GhidraClassLoader', '-cp', str(launcher),
                   'ghidra.GhidraLauncher', 'ghidra.app.util.headless.AnalyzeHeadless', c['project'], c['project_name'],
                   '-process', self.target.name, '-readOnly', '-noanalysis', '-max-cpu', '2',
                   '-scriptPath', str(Path(__file__).parent.resolve()), '-postScript', 'OwnerTrace.java', TARGET,
                   hex(start), hex(end), str(imports), str(output)]
        with (run / 'Output.local.txt').open('xb') as out, (run / 'Error.local.txt').open('xb') as err:
            child = subprocess.run(command, cwd=run, env=self.environment(run), stdin=subprocess.DEVNULL,
                                   stdout=out, stderr=err, timeout=120, check=False)
        self.check()
        self.command_checked = True
        if child.returncode or not output.is_file() or output.stat().st_size > 8 * 1024 * 1024:
            raise ValueError('direct_query_failed')
        facts = json.loads(output.read_text())
        if facts['schema'] != 1 or facts['provider'] != 'ghidra_direct' or facts['target_sha256'] != TARGET:
            raise ValueError('direct_identity_mismatch')
        if int(facts['start'],16) != start or int(facts['end'],16) != end:
            raise ValueError('direct_procedure_mismatch')
        validate(facts, start, end)
        state['dossiers'][str(handle['address'])] = dict(file=output.relative_to(self.store).as_posix(), sha256=digest(output))
        return facts, run, 'direct-' + digest(output)

    def action(self, request):
        if not isinstance(request, dict):
            raise ValueError('request_object_required')
        op = request.get('op')
        selector = 'relation' if op == 'loader_follow' else 'facet'
        options = RELATIONS if op == 'loader_follow' else FACETS
        if op not in ('loader_follow', 'loader_field_summary') or set(request) != {'op', 'handle', selector}:
            raise ValueError('request_scope_refused')
        if request[selector] not in options or not re.fullmatch('owner-[0-9a-f]{32}', request['handle']):
            raise ValueError('request_scope_refused')
        state = self.load()
        if state is None or request['handle'] not in state['registry']:
            raise ValueError('stale_handle')
        h = state['registry'][request['handle']]
        key = hashlib.sha256(canonical([TARGET, state['snapshot_sha256'], request])).hexdigest()
        if key in state['cache']:
            item = state['cache'][key]
            result = self.identity.local_path(str(self.store / item['file']))
            if digest(result) != item['sha256']:
                raise ValueError('cached_receipt_tampered')
            return json.loads(result.read_bytes())
        if state['actions'] >= 24 or state['no_progress'] >= 3:
            raise ValueError('analysis_budget_exhausted')
        if op == 'loader_follow' and request[selector] not in h['permitted_relations']:
            raise ValueError('relation_scope_refused')
        if op == 'loader_follow' and h['hop'] >= 3:
            raise ValueError('hop_budget_exhausted')
        if op == 'loader_field_summary' and h['kind'] != 'procedure':
            raise ValueError('procedure_handle_required')
        if h['kind'] == 'procedure' and h['address'] not in state['procedures']:
            if len(state['procedures']) >= 12:
                raise ValueError('procedure_budget_exhausted')
            state['procedures'].append(h['address'])
        state['actions'] += 1
        state['no_progress'] += 1
        self.save(state)
        rows, unknowns, total = [], [], 0
        evidence = h['evidence_id']
        if selector == 'relation' and request[selector] == 'serializer_slot5':
            if h['hop'] >= 3:
                raise ValueError('hop_budget_exhausted')
            root = next(r for r in self.image.roots() if r['vtable'] == h['vtable'])
            child = self.register(state, root['address'], 'procedure', h['hop'] + 1, evidence)
            rows = [dict(handle=child, edge='serializer_slot5', class_name=h['class_name'])]
            total = 1
        else:
            facts, run, evidence = self.query(state, h)
            unknowns = facts['unknowns'] + ['indirect_calls:' + str(len(facts['indirect']))]
            if selector == 'relation':
                relation = request[selector]
                candidates = []
                if relation == 'containing_procedure':
                    candidates = [h['address']]
                elif relation == 'callees':
                    candidates = [int(x['target'],16) for x in facts['calls']]
                elif relation in ('callers', 'data_xrefs'):
                    candidates = [int(x['site'],16) for x in facts['xrefs']
                                  if (x['data'] if relation == 'data_xrefs' else x['call'])]
                    unknowns.append('xref_inventory_incomplete')
                    if relation == 'data_xrefs':
                        candidates.extend(r['vtable'] + 40 for r in self.image.roots()
                                          if r['address'] == h['address'])
                for address in sorted(set(candidates)):
                    total += 1
                    if len(rows) >= 64 or h['hop'] >= 3:
                        continue
                    if relation == 'data_xrefs':
                        matches = [r for r in self.image.roots() if r['vtable'] + 40 == address and r['address'] == h['address']]
                        if matches:
                            root = matches[0]
                            fields = {k:v for k,v in root.items() if k != 'address'}
                            child = self.register(state, root['vtable'], 'class', h['hop'] + 1,
                                                  'pe-' + state['snapshot_sha256'], **fields)
                            rows.append(dict(handle=child, edge='data_xref_slot5', class_name=root['class_name'],
                                             provider='pe_rtti_unwind', root_evidence_id='pe-' + state['snapshot_sha256']))
                        else:
                            self.image.offset(address)
                            rows.append(dict(edge='data_reference', target_relative_offset=address - self.image.base, selectable=False))
                            unknowns.append('nonprocedure_data_reference')
                        continue
                    try:
                        start, end = self.image.procedure(address)
                    except ValueError:
                        unknowns.append('edge_without_unwind_boundary')
                        continue
                    try:
                        child = self.register(state, start, 'procedure', h['hop'] + 1, evidence)
                    except ValueError:
                        unknowns.append('registry_procedure_budget_exhausted')
                        continue
                    rows.append(dict(handle=child, edge=relation))
            else:
                facet = request[selector]
                field = dict(archive_reads='archive_reads', member_access='member_access', version_gates='numeric_predicates', fixups='stores')[facet]
                total = len(facts[field])
                rows = facts[field][:64]
                if facet == 'version_gates':
                    unknowns.append('numeric_comparisons_are_not_authenticated_version_gates')
                if facet == 'fixups':
                    unknowns.append('stores_are_not_authenticated_fixup_branches')
        result = dict(schema=1, status='static_evidence_observed', confidence='partial', op=op,
                      target_sha256=TARGET, snapshot_sha256=state['snapshot_sha256'], evidence_id=evidence,
                      provider=('pe_rtti_unwind_and_ghidra_direct' if request.get('relation') == 'data_xrefs'
                                else 'pe_rtti_unwind' if evidence.startswith('pe-') else 'ghidra_direct'),
                      rows=rows, total_candidates=total, truncated=total > len(rows),
                      complete=False, unknowns=sorted(set(unknowns + ['runtime_untraced', 'cad_acceptance_unmeasured'])),
                      actions=state['actions'], distinct_procedures=len(state['procedures']))
        envelope = dict(payload=result, hmac_sha256=sign(result, self.key))
        path = self.store / ('Receipt' + uuid.uuid4().hex + '.json')
        write_new(path, envelope)
        state['cache'][key] = dict(file=path.name, sha256=digest(path))
        if rows:
            state['no_progress'] = 0
        self.save(state)
        return envelope


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--config-sha256', required=True)
    parser.add_argument('--initialize', action='store_true')
    args = parser.parse_args()
    try:
        if sys.platform != 'win32':
            raise ValueError('windows_required')
        host = Host(args.config, args.config_sha256)
        job = contain()
        import msvcrt
        lock = host.store / 'Host.lock'
        if lock.exists():
            host.identity.local_path(str(lock))
        with lock.open('a+b') as stream:
            stream.seek(0)
            if not stream.read(1):
                stream.write(b'0')
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            if args.initialize:
                result = host.initialize()
            else:
                raw = sys.stdin.buffer.read(4097)
                if len(raw) > 4096:
                    raise ValueError('request_size')
                result = host.action(json.loads(raw))
            if not host.command_checked:
                host.check()
            print(json.dumps(result))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, struct.error):
        print(json.dumps(dict(status='refused', reason='local_scope_identity_or_budget_check_failed')))
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
