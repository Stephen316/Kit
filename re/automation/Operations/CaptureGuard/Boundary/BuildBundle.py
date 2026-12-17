import ast
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

repo = pathlib.Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip())
predecessor = pathlib.Path(sys.argv[1])
validation = json.loads(pathlib.Path(sys.argv[2]).read_bytes())
evidence_logs = [pathlib.Path(path) for path in sys.argv[3:]]
pin = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--untracked-files=no'], text=True).strip(), 'builder requires a clean committed pin'
prior = json.loads((predecessor / 'Manifest.json').read_bytes())
assert hashlib.sha256((predecessor / 'Manifest.json').read_bytes()).hexdigest() + '  Manifest.json\n' == (predecessor / 'Manifest.sha256').read_text(), 'predecessor manifest changed'
stage = predecessor.parent / ('CombinedPin-' + pin[:9])
runtime = stage.parent.parent
stage.mkdir()
source = stage / 'Source'
subprocess.run(['git', '-C', str(repo), 'worktree', 'add', '--detach', str(source), pin], check=True)
modules = source / 're/automation/Operations/CaptureGuard'
sys.path[:0] = [str(modules), str(source / 're/automation'), str(source / 'src')]
from PatchPassingGuard import PatchPassingGuard
from PatchCustodyGuard import PatchCustodyGuard
from PatchRecoveryGuard import PatchRecoveryGuard
from PatchAutoGuard import PatchAutoGuard
from KnownWer import Record
from ParallelHost import ParallelHost

raw = (runtime / 'GuardCombined.py').read_bytes()
old_guard = hashlib.sha256(raw).hexdigest()
assert old_guard == prior['original_guard_sha256'] == prior['runtime_files']['GuardCombined.py']['old_sha256'], 'live guard differs from the reviewed predecessor'
rollback = PatchPassingGuard(raw, old_guard)
rollback = PatchRecoveryGuard(rollback, hashlib.sha256(rollback).hexdigest())
(stage / 'RollbackGuard.py').write_bytes(rollback)
assert rollback == (predecessor / 'RollbackGuard.py').read_bytes(), 'rollback guard differs from the reviewed predecessor'
for patch in (PatchPassingGuard, PatchCustodyGuard, PatchRecoveryGuard, PatchAutoGuard):
    raw = patch(raw, hashlib.sha256(raw).hexdigest())
files = stage / 'Files'
files.mkdir()
(files / 'GuardCombined.py').write_bytes(raw)
names = ['AutoGate.py', 'CaptureAdmission.py', 'ClaimVariantHolds.py', 'VariantAcceptance.py', 'CanaryWorker.py', 'ParallelHost.py', 'MemoryAdmission.py',
    'HostJournal.py', 'HostRecovery.py', 'HostReclassify.py', 'KnownWer.py', 'WerEvents.ps1', 'PassingSuccessor.py', 'CustodyFiles.py', 'CustodyBoundary.py',
    'CustodyGuard.py', 'CustodyClient.py', 'CustodyLauncher.py', 'RecoveryHook.py', 'RecoveryService.py', 'RecoveryCanary.py', 'RecoveryEvidence.py', 'PromoteHost.py']
for name in names:
    shutil.copyfile(modules / name, files / name)
shutil.copyfile(predecessor / 'Files/RecoveryService.json', files / 'RecoveryService.json')
assert set(path.name for path in files.iterdir()) == set(prior['runtime_files']), 'runtime file roster differs from the reviewed predecessor'
shutil.copyfile(modules / 'Boundary/BundleOps.py', stage / 'BundleOps.py')
shutil.copyfile(modules / 'Boundary/CopyStatus.ps1', stage / 'CopyStatus.ps1')
old_prefix, new_prefix = str(predecessor), str(stage)
shutil.copytree(predecessor / 'Evidence', stage / 'Evidence')
for name in ('Reclassification.json', 'CanaryCases.json', 'SeedHoldout.json', 'SeedQualification.json', 'Run14RecaptureCases.json'):
    text = (predecessor / name).read_text(encoding='utf-8')
    (stage / name).write_text(text.replace(json.dumps(old_prefix)[1:-1], json.dumps(new_prefix)[1:-1]), encoding='utf-8')


def records(value):
    if isinstance(value, dict):
        if set(value) >= {'path', 'sha256'} and str(value['path']).startswith(new_prefix):
            yield value
        for item in value.values():
            yield from records(item)
    elif isinstance(value, list):
        for item in value:
            yield from records(item)


for name in ('Reclassification.json', 'Run14RecaptureCases.json'):
    found = list(records(json.loads((stage / name).read_bytes())))
    assert all(Record(row['path'])['sha256'] == row['sha256'] for row in found), 'rebased evidence record differs ' + name
    assert old_prefix not in (stage / name).read_text(encoding='utf-8'), 'evidence still binds the predecessor stage ' + name
fix_evidence = stage / 'Evidence/FixSuite'
if fix_evidence.exists():
    fix_evidence = fix_evidence / pin
fix_evidence.mkdir()
for path in evidence_logs:
    shutil.copyfile(path, fix_evidence / path.name)
preparation = stage / 'Evidence' / ('RoutinePreparation-' + pin)
preparation.mkdir()
with tempfile.TemporaryDirectory(dir=stage) as scratch:
    generated = pathlib.Path(scratch) / 'Plans'
    subprocess.run([sys.executable,'-B',str(modules/'CheckRoutineCohort.py'),'--output',str(generated)],cwd=source,check=True)
    metadata = json.loads((generated/'PreparationManifest.json').read_bytes())
    for name,row in metadata.items():
        for key in ('plan','host','stdout'):
            original = pathlib.Path(row[key])
            target = preparation / (name + '-' + original.name)
            shutil.copyfile(original,target)
            if Record(target)['sha256'] != row[key+'_sha256']:
                raise ValueError('preparation evidence changed: ' + key)
            row[key] = target.relative_to(stage).as_posix()
    (preparation/'PreparationManifest.json').write_text(json.dumps(metadata,indent=2))
validation['routine_preparation_manifest'] = Record(preparation/'PreparationManifest.json')
rollback_modules = ('ParallelHost.py', 'HostJournal.py', 'HostRecovery.py', 'HostReclassify.py', 'KnownWer.py', 'MemoryAdmission.py', 'WerEvents.ps1', 'PassingSuccessor.py')
for node in ast.walk(ast.parse(rollback)):
    for module in ([alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and node.module else []):
        local = module.split('.')[0] + '.py'
        if (files / local).exists():
            assert local in rollback_modules or (runtime / local).exists(), 'rollback guard imports a module rollback does not install ' + local
deployment = json.loads((runtime / 'CombinedDeployment.json').read_bytes())
with tempfile.TemporaryDirectory(dir=stage) as scratch:
    shutil.copyfile(runtime / 'ParallelHostFallback.json', pathlib.Path(scratch) / 'ParallelHostFallback.json')
    import win32com.client
    free = int(next(iter(win32com.client.GetObject('winmgmts:root/cimv2').ExecQuery('SELECT FreePhysicalMemory FROM Win32_OperatingSystem'))).FreePhysicalMemory) * 1024
    reclassified = ParallelHost(deployment['generated_host_policy'], scratch).reclassify(Record(stage / 'Reclassification.json'), free_memory_bytes=free, budget=deployment['memory_admission'])
old = stage / 'Old'
old.mkdir()
manifest = dict(prior, candidate_pin=pin, integration_branch=subprocess.check_output(['git', '-C', str(repo), 'rev-parse', '--abbrev-ref', 'HEAD'], text=True).strip(), predecessor_pin=prior['candidate_pin'],
    predecessor_manifest_sha256=hashlib.sha256((predecessor / 'Manifest.json').read_bytes()).hexdigest(),
    accepted_stop_candidates=sorted(set(prior['accepted_stop_candidates']) | {pin}), runtime_files={}, bundle_files={}, validation=validation,
    staging_reclassification=dict(selected=reclassified['selected'], free_memory_bytes=free))
for path in sorted(files.iterdir()):
    original = runtime / path.name
    current = hashlib.sha256(original.read_bytes()).hexdigest() if original.exists() else None
    assert current == prior['runtime_files'][path.name]['old_sha256'], 'live runtime differs from the reviewed predecessor ' + path.name
    if original.exists():
        shutil.copyfile(original, old / path.name)
    manifest['runtime_files'][path.name] = dict(old_sha256=current, new_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
assert hashlib.sha256((runtime / 'ParallelHostFallback.json').read_bytes()).hexdigest() == prior['fallback_sha256'], 'live fallback differs from the reviewed predecessor'
(stage / 'README.md').write_text((modules / 'Boundary/StageReadme.md').read_text(encoding='utf-8').replace('{pin}', pin).replace('{predecessor}', prior['candidate_pin']), encoding='utf-8')
for path in stage.rglob('*'):
    if not path.is_file() or path.is_relative_to(source) or path.name in ('Manifest.json', 'Manifest.sha256'):
        continue
    manifest['bundle_files'][path.relative_to(stage).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
(stage / 'Manifest.json').write_text(json.dumps(manifest, indent=2))
(stage / 'Manifest.sha256').write_text(hashlib.sha256((stage / 'Manifest.json').read_bytes()).hexdigest() + '  Manifest.json\n')
print(json.dumps(dict(stage=str(stage), candidate_pin=pin, manifest_sha256=Record(stage / 'Manifest.json')['sha256'], armed=False,
    staging_reclassification=manifest['staging_reclassification']), indent=2))
