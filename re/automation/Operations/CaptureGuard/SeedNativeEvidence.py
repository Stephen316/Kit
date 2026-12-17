from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import CatalogueCheckpoints
import hashlib
import pathlib


def verify_native(run,source,configured,source_pins,definition,batch,rows,result):
    from Records import digest

    records=result['result']['records']
    execution=records['execution']
    if (records['source_pins']!=source_pins or execution['tool_version']!=definition['tool_version']
        or execution['input_sha256']!={'cases':definition['options']['cases_sha256']}
        or execution['definition_sha256']!=digest(definition) or execution['rule_version']!=definition['rule_version']):
        raise ValueError('seed checkpoint execution differs from scheduled job or sources')
    checkpoints=CatalogueCheckpoints(run,records['execution'],configured,source_pins,read_only=True)
    checkpoints.stock=source/'re/solidworks/examples/.SLDPRT/example.SLDPRT'
    checkpoints.load([sample['case'] for sample in batch])
    roles={f'bundle.{index}' for index in range(len(batch))}
    if set(records['bundles'])!=roles or set(result['output_artifacts'])!=roles|{'report'}:
        raise ValueError('seed bundle roster differs from scheduled cases')
    for index,(sample,row) in enumerate(zip(batch,rows,strict=True)):
        key=sample['sample']
        proof=records['cases'][key]
        verified=checkpoints.reports[digest(sample['case'])]
        checkpoint=row['desktop_checkpoint']
        if (verified.get('verification_mode')!='fresh_process' or 'native_rejection' in verified
            or type(checkpoint['reused']) is not bool
            or checkpoint['sha256']!=verified['desktop_checkpoint']['sha256']
            or {k:v for k,v in row.items() if k not in ('desktop_checkpoint','native_batch')}
            !={k:v for k,v in verified.items() if k!='desktop_checkpoint'}):
            raise ValueError('seed report differs from independently verified native checkpoint')
        role=f'bundle.{index}'
        archives={pathlib.Path(item['path']).name:{k:item[k] for k in ('sha256','size_bytes')} for item in verified['archives']}
        if proof['bundle_artifact']!=role or proof['archives']!=archives or records['bundles'][role]!=archives:
            raise ValueError('seed bundle differs from its verified case archives')
        descriptor=result['output_artifacts'][role]
        verify_bundle(run,descriptor,archives)


def verify_bundle(run,descriptor,archives):
    from InferenceGrid.Authoring.ReadNative import ReadBundle
    from KnownWer import ReadRegular

    key_pin=descriptor['sha256']
    if not isinstance(key_pin,str) or len(key_pin)!=64 or any(c not in '0123456789abcdef' for c in key_pin):
        raise ValueError('invalid native bundle digest')
    content=ReadRegular(run/'Store/objects'/key_pin[:2]/key_pin)
    if descriptor!={'sha256':hashlib.sha256(content).hexdigest(),'size_bytes':len(content)}:
        raise ValueError('seed native bundle content differs from its descriptor')
    ReadBundle(content,archives)
