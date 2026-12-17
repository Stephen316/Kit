ï»¿# SPDX-License-Identifier: MIT
"""Discover frozen extrusion reservations without modifying owner state."""
import json
import sqlite3
from hashlib import sha256
from pathlib import Path

from CaseEvidence import ControlTokens
from ProgressCapture import CaseKey, Read, ValidateRequest, ValidReport
from Records import digest


def Discover(directory, registry_path, config_path, config_sha256, model, capture_revision, snapshot, working_reader):
    root = Path(directory).resolve(strict=True)
    ledger_path = root/'Reservations.sqlite3'
    registry_path = Path(registry_path).resolve(strict=True)
    config = Path(config_path).resolve(strict=True)
    settings = Read(config, config_sha256)
    if ledger_path.resolve(strict=True) != ledger_path:
        raise ValueError('reservation ledger redirected')
    files = {}
    for path in root.glob('*.json'):
        if path.is_symlink() or path.resolve(strict=True) != path:
            raise ValueError('intent file redirected')
        raw = path.read_bytes()
        files.setdefault(sha256(raw).hexdigest(), []).append((path, raw))
    with sqlite3.connect(ledger_path.as_uri()+'?mode=ro', uri=True) as db, \
         sqlite3.connect(registry_path.as_uri()+'?mode=ro', uri=True) as registry:
        db.execute('BEGIN')
        registry.execute('BEGIN')
        exposed = {r[0] for r in registry.execute('SELECT DISTINCT token FROM exposure')}
        matches = []
        for pin, raw in db.execute('SELECT id,payload FROM intents'):
            if sha256(raw).hexdigest() != pin:
                raise ValueError('reservation payload changed')
            intent = json.loads(raw)
            if (intent['model'] != model or intent['model_sha256'] != digest(model)
                    or intent['pins']['capture_revision'] != capture_revision
                    or intent['pins']['snapshot'] != snapshot
                    or intent['source_pins'].get('reader_revision') != digest(working_reader)):
                continue
            versions = files.get(pin, [])
            if len(versions) != 1 or versions[0][1] != raw:
                raise ValueError('original frozen intent file missing or ambiguous')
            baseline = intent['pins']['baseline']
            frozen = registry.execute('SELECT payload FROM frozen WHERE identity=?',(baseline,)).fetchone()
            if frozen is None or digest(json.loads(frozen[0])) != baseline:
                raise ValueError('frozen exposure baseline changed')
            if len(intent['cases']) != 2:
                raise ValueError('incomplete frozen pair')
            controls = []
            for index, item in enumerate(intent['cases']):
                case = item['selection']['case']
                tokens = ControlTokens(case)
                if tokens != set(item['tokens']) or not tokens.isdisjoint(exposed):
                    raise ValueError('reservation exposed or altered')
                for token in tokens:
                    if db.execute('SELECT intent,case_index FROM claims WHERE token=?',(token,)).fetchone() != (pin,index):
                        raise ValueError('reservation ownership lost')
                key = sha256(json.dumps(CaseKey(case),sort_keys=True).encode()).hexdigest()
                claim_path = config.parent/'ProgressCapture'/(key+'.json')
                control = dict(index=index, identity=item['identity'], state='reserved_inactive')
                if claim_path.exists():
                    claim = Read(claim_path)
                    request = claim['request']
                    requested, _ = ValidateRequest(request)
                    normalized = {k:v for k,v in case.items() if k != 'id'}
                    if (claim['normalized'] != normalized or claim['case'] != requested
                            or claim['revision'] != settings['capture_revision']
                            or claim['host_sha256'] != settings['host_sha256']
                            or request['snapshot'] != snapshot
                            or request['discriminator'] != 'Verify frozen extrusion dimensions '+pin):
                        raise ValueError('native claim differs from frozen intent')
                    folder = Path(claim['folder'])
                    if not folder.is_absolute() or folder.resolve(strict=True) != folder:
                        raise ValueError('native claim directory redirected')
                    if (dict(Read(folder/'Admission.json'),folder=str(folder)) != claim
                            or Read(folder/'ProgressCaptureRequest.json') != request):
                        raise ValueError('native admission differs from claim')
                    control.update(state='interrupted', folder=str(folder))
                    if (folder/'Report.json').exists():
                        report = Read(folder/'Report.json')
                        ValidReport(report,folder,normalized)
                        control.update(state='report_present', report_sha256=sha256((folder/'Report.json').read_bytes()).hexdigest())
                controls.append(control)
            if versions[0][0].read_bytes() != raw:
                raise ValueError('frozen intent changed during discovery')
            matches.append(dict(intent_path=str(versions[0][0]),intent_sha256=pin,cases=controls,
                                status='reserved_inactive' if all(c['state']=='reserved_inactive' for c in controls)
                                else 'requires_evidence_revalidation',capture_authorized=False))
        if len(matches) > 1:
            raise ValueError('multiple matching frozen reservations')
        if Read(config, config_sha256) != settings:
            raise ValueError('capture config changed during discovery')
        return matches[0] if matches else None
