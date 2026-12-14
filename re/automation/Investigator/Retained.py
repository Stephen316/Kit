import hashlib
import hmac
import json
import re
import subprocess
import types
from pathlib import Path

from Investigator.Privacy import check_public
from Investigator.Storage import digest, git, read


RELATIONS = ('containing_procedure', 'callers', 'callees', 'data_xrefs', 'serializer_slot5')
FACETS = ('archive_reads', 'member_access', 'version_gates', 'fixups')
TARGET = '2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()


class Retained:
    def __init__(self, spec):
        from Investigator.Loader import private, local

        if not isinstance(spec, dict) or set(spec) != {'descriptor', 'sha256'}:
            raise ValueError('retained_descriptor_shape')
        self.spec = spec
        self.private, self.local = private, local
        self.check()

    def pinned(self, path, expected, limit=64 * 1024 * 1024):
        from InferenceInputs import read_file

        if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
            raise ValueError('retained_digest_shape')
        raw = read_file(self.private(str(path)), limit)
        if digest(raw) != expected:
            raise ValueError('retained_artifact_changed')
        return raw

    def source(self, name):
        root, revision = self.profile['source_root'], self.profile['source_revision']
        path = 're/automation/OwnerTrace/' + name
        executable = 'C:/Program Files/Git/cmd/git.exe' if __import__('os').name == 'nt' else 'git'
        raw = subprocess.check_output([executable, '-C', root, 'show', revision + ':' + path], timeout=120)
        actual = self.local(str(Path(root) / path)).read_bytes()
        if digest(actual) != self.profile['source_sha256'][name] or actual.replace(b'\r\n', b'\n') != raw.replace(b'\r\n', b'\n'):
            raise ValueError('retained_source_changed')
        return raw

    def check(self):
        profile = json.loads(self.pinned(self.spec['descriptor'], self.spec['sha256'], 1024 * 1024))
        if set(profile) != {'schema', 'source_root', 'source_revision', 'source_sha256', 'budget', 'attempts'} or profile['schema'] != 1:
            raise ValueError('retained_profile_shape')
        if not re.fullmatch('[0-9a-f]{40}', profile['source_revision']):
            raise ValueError('retained_revision_shape')
        self.profile = profile
        if git(self.local(profile['source_root']), 'rev-parse', 'HEAD') != profile['source_revision']:
            raise ValueError('retained_source_revision_changed')
        sources = {name: self.source(name) for name in ('Host.py', 'Pe.py', 'Process.py', 'Validate.py', 'OwnerTrace.java')}
        validator = types.ModuleType('PinnedOwnerValidation')
        exec(compile(sources['Validate.py'], '<pinned-owner-validation>', 'exec'), validator.__dict__)
        self.validate = validator.validate
        budget = profile['budget']
        if set(budget) != {'path', 'sha256', 'actions', 'limit'} or type(budget['actions']) is not int or budget['actions'] != 24 or budget['limit'] != 24:
            raise ValueError('original_combined_budget_required')
        proof = json.loads(self.pinned(budget['path'], budget['sha256']))
        if proof['attempt_ledger']['total'] != 24 or sum(v for k, v in proof['attempt_ledger'].items() if k != 'total') != 24:
            raise ValueError('original_combined_budget_mismatch')
        if not isinstance(profile['attempts'], list) or not 1 <= len(profile['attempts']) <= 24:
            raise ValueError('retained_attempts_shape')
        self.attempts, self.handles = [], {}
        stores = set()
        for attempt in profile['attempts']:
            if set(attempt) != {'config', 'config_sha256', 'state_sha256', 'key_sha256', 'snapshot_sha256'}:
                raise ValueError('retained_attempt_shape')
            config = json.loads(self.pinned(attempt['config'], attempt['config_sha256']))
            store = self.private(config['store'], directory=True)
            if store in stores:
                raise ValueError('duplicate_retained_store')
            stores.add(store)
            key = self.pinned(store / 'Receipt.key', attempt['key_sha256'], 32)
            if len(key) != 32:
                raise ValueError('retained_key_shape')
            envelope = json.loads(self.pinned(store / 'Latest.json', attempt['state_sha256']))
            state = envelope['payload']
            if not hmac.compare_digest(envelope['hmac_sha256'], hmac.new(key, canonical(state), hashlib.sha256).hexdigest()):
                raise ValueError('retained_state_authentication')
            if state['config_sha256'] != attempt['config_sha256'] or state['snapshot_sha256'] != attempt['snapshot_sha256']:
                raise ValueError('retained_state_identity')
            snapshot = json.loads(self.pinned(store / state['root_id'] / 'RootSnapshot.json', attempt['snapshot_sha256']))
            self.pinned(store / state['root_id'] / 'Rea.local.json', snapshot['rea_result_sha256'], 16 * 1024 * 1024)
            if snapshot['target_sha256'] != TARGET or snapshot['source_sha256'] != config['sources'] or snapshot['binding_sha256'] != config['binding_sha256'] or snapshot['project_sha256'] != config['project_sha256']:
                raise ValueError('retained_snapshot_identity')
            binding = json.loads(self.pinned(config['binding'], config['binding_sha256'], 1024 * 1024))
            if binding['target_sha256'] != TARGET:
                raise ValueError('retained_target_identity')
            self.pinned(binding['target'], TARGET, 256 * 1024 * 1024)
            original_sources = {Path(path).name: expected for path, expected in config['sources'].items()}
            repaired = all(original_sources.get(name) == profile['source_sha256'][name]
                for name in ('Host.py', 'Pe.py', 'Process.py', 'Validate.py', 'OwnerTrace.java'))
            current = dict(store=store, state=state, key=key, config=config, repaired=repaired, facts={}, roots=snapshot.get('roots', []))
            for address, item in state['dossiers'].items():
                path = self.artifact(store, item['file'])
                facts = json.loads(self.pinned(path, item['sha256'], 8 * 1024 * 1024))
                if facts['schema'] != 1 or facts['provider'] != 'ghidra_direct' or facts['target_sha256'] != TARGET or int(facts['start'], 16) != int(address):
                    raise ValueError('retained_dossier_identity')
                checked = facts
                if not isinstance(facts['xrefs'], list) or len(facts['xrefs']) > 50000:
                    raise ValueError('retained_xref_budget')
                if not repaired and facts['xrefs'] and all(set(row) == {'site', 'call'} for row in facts['xrefs']):
                    if any(type(row['call']) is not bool or not re.fullmatch('[0-9a-f]{1,16}', row['site']) for row in facts['xrefs']):
                        raise ValueError('retained_legacy_xref_shape')
                    checked = dict(facts, xrefs=[])
                self.validate(checked, int(facts['start'], 16), int(facts['end'], 16))
                current['facts'][address] = (facts, item['sha256'])
            for item in state['cache'].values():
                receipt = json.loads(self.pinned(self.artifact(store, item['file']), item['sha256']))
                payload = receipt['payload']
                if not hmac.compare_digest(receipt['hmac_sha256'], hmac.new(key, canonical(payload), hashlib.sha256).hexdigest()):
                    raise ValueError('retained_receipt_authentication')
                if payload['target_sha256'] != TARGET or payload['snapshot_sha256'] != attempt['snapshot_sha256']:
                    raise ValueError('retained_receipt_identity')
            for handle, value in state['registry'].items():
                if handle != 'owner-' + hmac.new(key, canonical(value), hashlib.sha256).hexdigest()[:32] or value['target_sha256'] != TARGET or value['snapshot_sha256'] != attempt['snapshot_sha256']:
                    raise ValueError('retained_handle_authentication')
                if not re.fullmatch('owner-[0-9a-f]{32}', handle) or handle in self.handles:
                    raise ValueError('retained_handle_collision')
                self.handles[handle] = (current, value)
            self.attempts.append(current)
        if any(type(a['state']['actions']) is not int or a['state']['actions'] < 1 for a in self.attempts) or sum(a['state']['actions'] for a in self.attempts) > 24:
            raise ValueError('retained_charge_mismatch')

    def artifact(self, store, name):
        if not isinstance(name, str) or '\\' in name or ':' in name or '..' in Path(name).parts or Path(name).is_absolute():
            raise ValueError('retained_artifact_scope')
        path = self.local(str(store / name))
        if not path.resolve().is_relative_to(store.resolve()):
            raise ValueError('retained_artifact_scope')
        return path

    def provenance(self, attempt, value):
        evidence = value['evidence_id']
        if value['provider'] == 'pe_rtti_unwind':
            return evidence == 'pe-' + attempt['state']['snapshot_sha256']
        if value['kind'] == 'class':
            return False
        return value['provider'] == 'ghidra_direct' and evidence.startswith('direct-') and evidence[7:] in {v[1] for v in attempt['facts'].values()}

    def subject(self, handle):
        attempt, value = self.handles[handle]
        identity = 'subject-' + hashlib.sha256(canonical([TARGET, value['kind'], value['address']])).hexdigest()[:24]
        field = 'vtable' if value['kind'] == 'class' else 'address'
        roots = sorted({row['class_name'] for row in attempt['roots']
                        if row.get(field) == value['address']})
        if any(not isinstance(name, str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_:]{0,127}', name) for name in roots):
            raise ValueError('retained_subject_identity')
        relation = ('primary_class' if value['kind'] == 'class' else 'primary_vtable_slot5') if roots else 'unresolved'
        fields = list(FACETS) if value['kind'] == 'procedure' and str(value['address']) in attempt['facts'] else []
        follows = []
        if attempt['repaired'] and value['hop'] < 3:
            for choice in value['permitted_relations']:
                request = dict(op='loader_follow', handle=handle, relation=choice)
                key = hashlib.sha256(canonical([TARGET, value['snapshot_sha256'], request])).hexdigest()
                if key in attempt['state']['cache']:
                    follows.append(choice)
        return dict(subject_id=identity, subject_label=', '.join(roots) if roots else value['kind'] + ' with unresolved root relationship',
                    root_relationship=relation, root_class_names=roots, subject_provider=value['provider'], subject_evidence_id=value['evidence_id'],
                    available_cached_operations=dict(loader_follow=follows, loader_field_summary=fields))

    def capability(self):
        self.check()
        return check_public(dict(status='retained_only_budget_exhausted', actions=24, action_limit=24,
            analyzer_actions_remaining=0, operations=['loader_follow', 'loader_field_summary'],
            handles=[dict(handle=h, kind=v['kind'], hop=v['hop'], **self.subject(h)) for h, (a, v) in self.handles.items() if self.provenance(a, v)],
            quarantined_receipts=sum(len(a['state']['cache']) for a in self.attempts if not a['repaired']),
            unknowns=['partial_static_only', 'active_display_to_driving_parameter_join_unproven', 'cad_acceptance_unmeasured']))

    def action(self, op, handle, **selection):
        self.check()
        selector, options = ('relation', RELATIONS) if op == 'loader_follow' else ('facet', FACETS)
        if op not in ('loader_follow', 'loader_field_summary') or set(selection) != {selector} or selection[selector] not in options or not re.fullmatch('owner-[0-9a-f]{32}', handle):
            raise ValueError('retained_request_scope')
        if handle not in self.handles:
            raise ValueError('retained_unknown_handle')
        attempt, value = self.handles[handle]
        base = dict(op=op, handle=handle, **selection, **self.subject(handle), actions=24, action_limit=24, analyzer_launches=0,
                    confidence='partial', complete=False, target_sha256=TARGET,
                    snapshot_sha256=attempt['state']['snapshot_sha256'],
                    source_revision=self.profile['source_revision'], original_state_sha256=next(
                        a['state_sha256'] for a in self.profile['attempts'] if a['config_sha256'] == attempt['state']['config_sha256']))
        def missing(reason):
            return check_public(dict(base, status='capability_unavailable', reason=reason, rows=[]))
        if not self.provenance(attempt, value):
            return missing('quarantined_pe_class_provenance')
        choice = selection[selector]
        if op == 'loader_follow':
            if choice not in value['permitted_relations']:
                raise ValueError('retained_relation_scope')
            if value['hop'] >= 3:
                return missing('original_hop_budget_exhausted')
            cache_key = hashlib.sha256(canonical([TARGET, value['snapshot_sha256'], dict(op=op, handle=handle, **selection)])).hexdigest()
            item = attempt['state']['cache'].get(cache_key)
            if item is None:
                return missing('analysis_budget_exhausted_uncached_' + choice)
            if not attempt['repaired']:
                return missing('quarantined_pre_repair_receipt_' + choice)
            receipt = json.loads(self.pinned(self.artifact(attempt['store'], item['file']), item['sha256']))
            payload = receipt['payload']
            if payload.get('op') != op or payload.get('confidence') != 'partial' or payload.get('complete') is not False:
                raise ValueError('retained_receipt_contract')
            rows, omitted = [], 0
            for row in payload['rows']:
                child = row.get('handle')
                if child is None:
                    offset = row.get('target_relative_offset')
                    if (row.get('edge') == 'data_reference' and row.get('selectable') is False
                            and type(offset) is int and 0 <= offset < 2 ** 64):
                        rows.append(dict(edge='data_reference', target_relative_offset=offset, selectable=False))
                    else:
                        omitted += 1
                    continue
                if child not in self.handles or not self.provenance(*self.handles[child]):
                    return missing('quarantined_returned_handle_provenance')
                rows.append(dict(handle=child, edge=row['edge'], **self.subject(child)))
            return check_public(dict(base, status='authenticated_retained_receipt', rows=rows,
                receipt_sha256=item['sha256'], provider=payload['provider'],
                total_candidates=payload['total_candidates'], truncated=payload['truncated'] or omitted > 0,
                omitted_rows=omitted, unknowns=payload['unknowns']))
        if value['kind'] != 'procedure':
            raise ValueError('retained_procedure_required')
        dossier = attempt['facts'].get(str(value['address']))
        if dossier is None:
            return missing('analysis_budget_exhausted_uncached_dossier_' + choice)
        facts, facts_digest = dossier
        field = dict(archive_reads='archive_reads', member_access='member_access', version_gates='numeric_predicates', fixups='stores')[choice]
        rows = [{k: v for k, v in row.items() if k != 'site'} for row in facts[field][:64]]
        return check_public(dict(base, status='authenticated_retained_facts_projection', rows=rows,
            facts_sha256=facts_digest, evidence_id='direct-' + facts_digest, provider='ghidra_direct',
            original_receipts='quarantined' if not attempt['repaired'] else 'retained',
            total_candidates=len(facts[field]), truncated=len(facts[field]) > 64,
            unknowns=facts['unknowns'] + ['runtime_untraced', 'active_display_to_driving_parameter_join_unproven',
                'historical_xrefs_not_admitted_as_data_references',
                'numeric_comparisons_are_not_authenticated_version_gates', 'stores_are_not_authenticated_fixup_branches', 'cad_acceptance_unmeasured']))
