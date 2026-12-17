import argparse
import hashlib
import pathlib


def Build(source, expected):
    raw = pathlib.Path(source).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('stopped-guard baseline hash changed')
    text = raw.decode().replace('\r\n', '\n')
    changes = [
        ("from ParallelHost import ParallelHost\n", "from ParallelHost import ParallelHost\nfrom AutoGate import AutoGate\nfrom CaptureAdmission import Publish, Snapshot\n"),
        ("state.update(deployment.get('restore_state',{}))\n", "state.update(deployment.get('restore_state',{}))\nauto_gate=AutoGate(guard,deployment,host_policy)\nstate['variant_acceptance']=str(auto_gate.path)\n"),
        ("    state['adopted_supervisors']=adopted\n", "    state['adopted_supervisors']=adopted\n    if not (root/'re/automation/Operations/CaptureGuard/CaptureAdmission.py').is_file() or 'CaptureAdmission import Admission' not in (root/'re/automation/Supervisor.py').read_text():\n        raise RuntimeError('generated source requires cooperative capture admission')\n    for entry in entries:\n        entry.setdefault('source_pin',pin)\n        if entry.get('historical'):\n            continue\n        source=pathlib.Path(entry.get('source_root',root))\n        if not (source/'re/automation/Operations/CaptureGuard/CaptureAdmission.py').is_file() or 'CaptureAdmission import Admission' not in (source/'re/automation/Supervisor.py').read_text():\n            raise RuntimeError('cohort requires natural drain before cooperative capture admission: '+entry['name'])\n        entry['capture_gate']=True\n        Publish(entry['run'],'superseded' if entry.get('superseded') else 'boundary',Snapshot(entry['run']),'startup evidence reconciliation')\n"),
        ("bases=[sample for sample in default['samples'].values() if sample['case']['recipe'] not in ('P05','revolve-cut')]", "bases=[sample for sample in default['samples'].values() if auto_gate.eligible(sample['case']['recipe'],pin)]"),
        ("    prioritize(entry)\n    entry['counts']=counts(entry)\n    entries.append(entry)", "    entry.update(source_pin=pin,source_root=str(root),capture_gate=True)\n    Publish(run,'boundary',Snapshot(run),'new cohort awaits acceptance reconciliation')\n    prioritize(entry)\n    entry['counts']=counts(entry)\n    entries.append(entry)"),
        ("entry['settled']=entry.get('historical',False) or entry['counts']['capture_pending']==0", "entry['settled']=entry.get('historical',False) or entry.get('superseded',False) or entry['counts']['capture_pending']==0"),
        ("        host_policy.observe(entries)\n        total=", "        host_policy.observe(entries)\n        auto_gate.observe(entries)\n        canary_admission=int(next(iter(wmi.ExecQuery('SELECT FreePhysicalMemory FROM Win32_OperatingSystem'))).FreePhysicalMemory)>=7*1024*1024 and shutil.disk_usage(home).free>=50*1024**3\n        auto_gate.boundary(entries,any(name=='sldworks.exe' for _,name,_,_ in processes()),canary_admission)\n        total="),
        ("            if entry['counts']['capture_pending']==0:\n", "            if entry.get('superseded') or entry['counts']['capture_pending']==0:\n"),
        ("native_pending=sum(entry['counts']['capture_pending'] for entry in entries if entry['name'] in children)", "native_pending=sum(entry['counts']['capture_pending'] for entry in entries if entry['name'] in children and not entry.get('superseded'))"),
    ]
    for before, after in changes:
        if text.count(before) != 1:
            raise ValueError('guard baseline anchor missing or ambiguous: ' + before[:80])
        text = text.replace(before, after)
    compile(text, 'GuardCombined.py', 'exec')
    return text


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--guard', type=pathlib.Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--output', type=pathlib.Path, required=True)
    arguments = parser.parse_args()
    candidate = Build(arguments.guard, arguments.sha256)
    with arguments.output.open('x') as output:
        output.write(candidate)
