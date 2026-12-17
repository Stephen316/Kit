# SPDX-License-Identifier: MIT
"""Read sealed ProgressCapture controls into extrusion qualification evidence."""
import json
from hashlib import sha256
from pathlib import Path

from CaseEvidence import ControlTokens, Observe
from OperationFields import Examples
from ProgressCapture import CaseKey, Read, ValidateRequest, ValidReport
from Records import digest


def Ingest(intent_path, intent_sha256, config_path, config_sha256, *, replay=None, check_owner=None):
    from convert.adapters.solidworks import SldprtArchive
    raw = Path(intent_path).read_bytes()
    if sha256(raw).hexdigest() != intent_sha256:
        raise ValueError('frozen intent changed')
    intent = json.loads(raw)
    config = Path(config_path).resolve(strict=True)
    settings = Read(config, config_sha256)
    if settings['capture_revision'] != intent['pins']['capture_revision']:
        if not replay or not callable(check_owner):
            raise ValueError('capture revision differs from frozen intent')
        from PrepareExtrusionCapture import Prepare
        prepared=Prepare(intent_path,intent_sha256,replay["path"],replay["sha256"],
                         config,config_sha256,0,check_owner)
        if prepared["new_claims"]!=0:
            raise ValueError("unsealed cross-revision request")
    result = []
    for item in intent['cases']:
        case = {k:v for k,v in item['selection']['case'].items() if k != 'id'}
        identity = sha256(json.dumps(CaseKey(case), sort_keys=True).encode()).hexdigest()
        claim_path = config.parent/'ProgressCapture'/(identity+'.json')
        if not claim_path.exists():
            raise ValueError('frozen capture pair not yet sealed: missing owner claim')
        claim = Read(claim_path)
        folder = Path(claim['folder'])
        if not folder.is_absolute() or folder.resolve(strict=True) != folder:
            raise ValueError('capture folder redirected')
        if not (folder/'Report.json').exists():
            raise ValueError('frozen capture pair not yet sealed: missing report')
        request = claim['request']
        requested, _ = ValidateRequest(request)
        if (claim['normalized'] != case or claim['case'] != requested
                or claim['revision'] != settings['capture_revision']
                or claim['host_sha256'] != settings['host_sha256']
                or request['snapshot'] != intent['pins']['snapshot']
                or request['discriminator'] != 'Verify frozen extrusion dimensions '+intent_sha256
                or Read(folder/'ProgressCaptureRequest.json') != request
                or dict(Read(folder/'Admission.json'), folder=str(folder)) != claim):
            raise ValueError('capture admission does not match frozen intent')
        report = Read(folder/'Report.json')
        ValidReport(report, folder, case)
        measurements = report['measurements']
        native = folder/'Native'
        batch = report['native_batch']
        if batch['case_count'] != 1 or Path(batch['directory']) != native:
            raise ValueError('invalid native batch')
        Read(native/'BatchManifest.json', batch['manifest_sha256'])
        cfg = report['configuration_sha256']
        base = native/('Case'+cfg[:16])
        if Read(base/'ConfiguredCase.json', cfg) != case or measurements['configured_case'] != case:
            raise ValueError('configured case changed')
        output = base/case['recipe']
        receipt = Read(output/'receipt.json')
        if (receipt != report['receipt'] or receipt['errors'] != 0
                or receipt['configuration_sha256'] != cfg or measurements['configuration_sha256'] != cfg
                or receipt['native_files'] != measurements['saves']
                or Read(output/'measurements.json', receipt['measurement_receipt_sha256']) != measurements):
            raise ValueError('native receipt or measurements changed')
        sources = {a['file']:Path(a['path']).read_bytes() for a in report['archives']}
        checkpoint = digest(report)
        samples = Examples(measurements, sources, checkpoint, observer=Observe)
        if len(samples) < 3 or len({s['source'] for s in samples}) != len(samples):
            raise ValueError('missing or duplicate native saves')
        tokens = set(ControlTokens(case)) | {'source:'+digest(claim), 'checkpoint:'+checkpoint}
        for sample in samples:
            tokens.add('archive:'+sample['source'])
            stream = SldprtArchive.from_bytes(sample['raw']).streams['Contents/Config-0-ResolvedFeatures']
            if not stream:
                raise ValueError('missing resolved features')
            tokens.add('resolved:'+sha256(stream).hexdigest())
        if Read(claim_path) != claim or Read(folder/'Report.json') != report or Path(intent_path).read_bytes() != raw:
            raise ValueError('capture evidence changed during ingestion')
        result.append(dict(case=item['selection']['case'], source=[str(claim_path), digest(claim)],
                           samples=samples, tokens=sorted(tokens)))
    return result
