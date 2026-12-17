# SPDX-License-Identifier: MIT
"""Verify a proposed controller-only transition without launching the native owner."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from ProgressCapture import Read, Worktree


def Verify(status_path, status_sha256, deployment_path, deployment_sha256,
           controller_root, controller_revision, cohort_name):
    status_path = Path(status_path).resolve(strict=True)
    state = Read(status_path,status_sha256)
    deployment_path = Path(deployment_path).resolve(strict=True)
    if deployment_path != status_path.parent/'CombinedDeployment.json':
        raise ValueError('not the active owner deployment')
    deployment = Read(deployment_path,deployment_sha256)
    matches = [e for e in state['cohorts'] if e['name']==cohort_name]
    if len(matches) != 1:
        raise ValueError('unknown owner cohort')
    entry, = matches
    native = Path(entry['source_root']).resolve(strict=True)
    control = Path(controller_root).resolve(strict=True)
    Worktree(native,entry['source_pin'])
    Worktree(control,controller_revision)
    run = Path(entry['run']).resolve(strict=True)
    for name,pin in entry['hashes'].items():
        if sha256((run/name).read_bytes()).hexdigest()!=pin:
            raise ValueError('sealed owner input changed: '+name)
    registry = json.loads((run/'Registry.json').read_bytes())
    scripts = {}
    for name, runner in registry['runners'].items():
        for item in runner['argv']:
            if not isinstance(item,str) or not item.lower().endswith('.py'):
                continue
            script = Path(item).resolve(strict=True)
            if not script.is_relative_to(native):
                raise ValueError('saved worker is outside the original source checkout')
            relative = script.relative_to(native).as_posix()
            committed = subprocess.check_output(['git','-C',str(native),'show',entry['source_pin']+':'+relative])
            if script.read_bytes().replace(b'\r\n',b'\n') != committed.replace(b'\r\n',b'\n'):
                raise ValueError('saved worker differs from original revision')
            scripts[name] = dict(path=str(script),sha256=sha256(script.read_bytes()).hexdigest())
    if not scripts:
        raise ValueError('no pinned original worker scripts')
    def Controller(root):
        source = root/'re/automation/Controller.py'
        result = subprocess.run([sys.executable,'-I','-B','-c',
            'import runpy,sys;sys.path.insert(0,sys.argv[1]);sys.argv=[sys.argv[2],"--help"];runpy.run_path(sys.argv[0],run_name="__main__")',
            str(source.parent),str(source)],capture_output=True,timeout=60,check=True)
        return dict(path=str(source),sha256=sha256(source.read_bytes()).hexdigest(),
                    fence='held-capture-fence' in result.stdout.decode(errors='replace'))
    old = Controller(native)
    new = Controller(control)
    if not new['fence']:
        raise ValueError('selected controller does not enforce the precharged claim fence')
    if old['fence'] and native == control:
        raise ValueError('transition must not relabel the original controller as a new control source')
    guard = status_path.parent/'GuardCombined.py'
    guard_raw = guard.read_bytes()
    binding = deployment.get('held_recovery_controller')
    expected = dict(cohort=cohort_name,native_root=str(native),native_revision=entry['source_pin'],
                    controller_root=str(control),controller_revision=controller_revision,
                    supervisor_script=str(control/'re/automation/Supervisor.py'),
                    guard_sha256=sha256(guard_raw).hexdigest())
    reasons = []
    if binding != expected:
        reasons.append('owner deployment has no exact controller-only transition binding')
    if b'SupervisorFenceOverlay.py' not in guard_raw:
        reasons.append('owner guard does not launch a reviewed held-cohort supervisor overlay')
    if old['fence'] is False:
        reasons.append('original saved supervisor resolves the unfenced original controller')
    Worktree(native,entry['source_pin'])
    Worktree(control,controller_revision)
    if Read(status_path,status_sha256)!=state or Read(deployment_path,deployment_sha256)!=deployment or guard.read_bytes()!=guard_raw:
        raise ValueError('owner inputs changed during transition verification')
    return dict(status='held',cohort=cohort_name,original_revision=entry['source_pin'],
                controller_revision=controller_revision,old_controller=old,new_controller=new,
                worker_scripts=scripts,reasons=reasons,capture_authorized=False,
                fence_installed=False,source_transition_authorized=False)
