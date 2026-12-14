import argparse
import functools
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads(Path(path).read_bytes())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(root, *arguments):
    return subprocess.check_output(['git','-C',str(root),*arguments],text=True,timeout=30).strip()


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--native-root',required=True,type=Path)
    parser.add_argument('--admission',required=True,type=Path)
    parser.add_argument('--admission-sha256',required=True)
    options, arguments = parser.parse_known_args()
    raw=options.admission.read_bytes()
    if digest(raw)!=options.admission_sha256:raise ValueError('supervisor admission changed before dispatch')
    receipt=read(options.admission)
    folder=options.admission.parent/'ControllerAdmissions'/receipt['admission_sha256']
    authority_path=folder/'Authority.json'
    authority=read(authority_path)
    overlay=receipt['supervisor_overlay']
    programme=options.admission.parent.resolve(strict=True)
    catalogue=programme/'Catalogue'
    values=arguments[1:] if arguments[:1]==['--'] else arguments
    expected=['--directory',str(catalogue),'--batch-format','solidworks','--max-seconds','86400','--resume']
    if values not in (expected,expected+['--native-ready']):
        raise ValueError('supervisor overlay permits only the original catalogue pending resume')
    binding=read(programme/'CapturePriorityController.json')
    before=read(folder/'Before.json')
    if (digest(authority_path.read_bytes())!=receipt['admission_sha256'] or authority.get('supervisor_overlay')!=overlay
        or read(folder/'Receipt.json')!=receipt or overlay['root']!=str(ROOT)
        or git(ROOT,'rev-parse','HEAD')!=overlay['revision']
        or git(ROOT,'status','--porcelain','--untracked-files=no','--','re/automation','src','tools')
        or str(options.native_root)!=authority['native_root']
        or git(options.native_root,'rev-parse','HEAD')!=overlay['native_worker_revision']
        or digest((programme/'ProgrammeCataloguePlan.json').read_bytes())!=receipt['plan_sha256']
        or digest((programme/'CapturePriorityController.json').read_bytes())!=receipt['controller_sha256']
        or binding['controller_root']!=str(ROOT) or binding['controller_revision']!=overlay['revision']
        or binding['native_root']!=str(options.native_root)
        or any(digest((programme/path).read_bytes())!=pin for path,pin in before['fixed'].items())):
        raise ValueError('supervisor overlay lacks exact source and native custody authority')
    if git(options.native_root,'status','--porcelain','--untracked-files=no','--','re/automation','src','tools'):
        raise ValueError('original native executor has modified pinned bytes')
    for root in (ROOT,options.native_root):
        if any(path.endswith('.py') for path in git(root,'ls-files','--others','--','re/automation','src','re/Fusion/Study').splitlines()):
            raise ValueError('untracked Python cannot shadow a pinned supervisor or native import closure')
    bases=(Path(sys.base_prefix).resolve(),Path(sys.prefix).resolve())
    sys.path=[str(options.native_root/'re/automation'),str(options.native_root/'src'),
              *[path for path in sys.path if path and any(Path(path).resolve().is_relative_to(base) for base in bases)]]
    recovery_spec=importlib.util.spec_from_file_location('AdmittedSupervisorRecovery',ROOT/'re/automation/EncoderRoundTrip/SupervisorRecovery.py')
    recovery_module=importlib.util.module_from_spec(recovery_spec)
    recovery_spec.loader.exec_module(recovery_module)
    if ('--native-ready' in values) != recovery_module.pending_recovery(programme,receipt):
        raise ValueError('native resource readmission differs from its unconsumed predecessor recovery')
    from InferenceGrid import CatalogueBatch
    spec=importlib.util.spec_from_file_location('AdmittedCatalogueBatch',ROOT/'re/automation/InferenceGrid/CatalogueBatch.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    chunk=int(os.environ['KIT_SUPERVISOR_OVERLAY_CHUNK'])
    if chunk<=receipt['supervisor_recovery']['predecessor_chunk'] or not (programme/f'CatalogueChunk{chunk:06}.log').is_file():
        raise ValueError('supervisor overlay lacks its active programme chunk')
    CatalogueBatch.RunSupervisor=functools.partial(module.RunSupervisor,SupervisorRoot=ROOT,OverlayAdmission=receipt,
                                                  OverlayChunk=chunk,OverlayReady='--native-ready' in values)
    script=options.native_root/'re/automation/InferenceGrid/RunFeatureCatalogue.py'
    sys.argv=[str(script),*values]
    runpy.run_path(str(script),run_name='__main__')


if __name__=='__main__':
    main()
