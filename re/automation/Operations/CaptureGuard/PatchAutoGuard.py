import hashlib


def PatchAutoGuard(raw, expected_sha256):
    if hashlib.sha256(raw).hexdigest()!=expected_sha256:
        raise ValueError('combined guard differs from reviewed source')
    source=raw.decode('utf-8').replace('\r\n','\n')
    changes=[
        ('from ParallelHost import ParallelHost\n','from ParallelHost import ParallelHost, RoutineHost\nfrom AutoGate import AutoGate\nfrom CaptureAdmission import Publish, Snapshot\n'),
        ("state.update(deployment.get('restore_state',{}))\n","state.update(deployment.get('restore_state',{}))\nauto_gate=AutoGate(guard,deployment,host_policy)\nstate['variant_acceptance']=str(auto_gate.path)\nstate['held_variants']=auto_gate.held_variants(pin)\n"),
        ('    bases,selection_receipt=SelectBases(bases,entries,pin)\n',
         "    selected_host,host_receipt=RoutineHost(guard,host_receipt)\n"
         "    repair_canaries={variant for receipt in auto_gate.acceptance.record['canaries'] if receipt['accepted'] and receipt['source']==pin for variant in receipt['variants']}\n"
         "    bases,selection_receipt=SelectBases(bases,entries,pin,repair_canaries=repair_canaries)\n"
         "    bases=[sample for sample in bases if auto_gate.eligible(sample['case']['recipe'],pin)]\n"
         "    if not bases:\n        raise ValueError('no source bound passing variant after native exclusion')\n"),
        ("    prioritize(entry)\n    entry['counts']=counts(entry)\n    entries.append(entry)",
         "    entry.update(source_pin=pin,source_root=str(root),capture_gate=True)\n"
         "    Publish(run,'boundary',Snapshot(run),'new cohort requires variant evidence reconciliation')\n"
         "    prioritize(entry)\n    entry['counts']=counts(entry)\n    entries.append(entry)"),
        ("entry['settled']=entry.get('historical',False) or entry['counts']['capture_pending']==0",
         "entry['settled']=entry.get('historical',False) or entry.get('superseded',False) or entry['counts']['capture_pending']==0"),
        ("    state['adopted_supervisors']=adopted\n",
         "    state['adopted_supervisors']=adopted\n"
         "    for entry in entries:\n"
         "        entry.setdefault('source_pin',pin)\n"
         "        entry['acceptance_evidence']=True\n"
         "        if entry.get('historical'):\n            continue\n"
         "        source=pathlib.Path(entry.get('source_root',root))\n"
         "        cooperative=(source/'re/automation/Operations/CaptureGuard/CaptureAdmission.py').is_file() and 'CaptureAdmission import Admission' in (source/'re/automation/Supervisor.py').read_text()\n"
         "        if not cooperative:\n"
         "            snapshot=Snapshot(entry['run'])\n"
         "            if snapshot['pending'] or snapshot['open_attempts']:\n                raise RuntimeError('noncooperative source must drain naturally before variant gating: '+entry['name'])\n"
         "            entry.update(historical=True,settled=True,variant_handover='naturally completed noncooperative cohort retained for evidence')\n"
         "            continue\n"
         "        entry['capture_gate']=True\n"
         "        Publish(entry['run'],'superseded' if entry.get('superseded') else 'boundary',Snapshot(entry['run']),'startup evidence reconciliation')\n"),
        ("            if entry['counts']['capture_pending']==0:\n","            if entry.get('superseded') or entry['counts']['capture_pending']==0:\n"),
        ("native_pending=sum(entry['counts']['capture_pending'] for entry in entries if entry['name'] in children)",
         "native_pending=sum(entry['counts']['capture_pending'] for entry in entries if entry['name'] in children and not entry.get('superseded'))")]
    for before,after in changes:
        if source.count(before)!=1:raise ValueError('combined variant patch anchor absent or ambiguous: '+before[:80])
        source=source.replace(before,after)
    source=source.replace('from ParallelHost import ParallelHost, RoutineHost\n',
                          'from ParallelHost import ParallelHost, RoutineHost, PrepareCommand, ResumeCommand\n')
    lines=source.splitlines(keepends=True)
    for marker, replacement in (("'--authoring-cases'", 'PrepareCommand(root,run,mode,case_file,selected_host)'),
                                ("'--resume'", 'ResumeCommand(entry_root,run)')):
        indices=[i for i,line in enumerate(lines) if line.startswith('    command=[sys.executable,') and marker in line]
        if len(indices)!=1:
            raise ValueError('guard cohort command missing or ambiguous: '+marker)
        lines[indices[0]]='    command='+replacement+'\n'
    matches=[i for i,line in enumerate(lines) if line.startswith('        host_policy.observe(entries,')]
    if len(matches)!=1:raise ValueError('combined variant patch requires the unique loop observation')
    insertion=matches[0]+1
    lines.insert(insertion,"        auto_gate.host_policy=host_policy\n        auto_gate.observe(entries)\n        variant_free_bytes=int(next(iter(wmi.ExecQuery('SELECT FreePhysicalMemory FROM Win32_OperatingSystem'))).FreePhysicalMemory)*1024\n        auto_gate.boundary(entries,any(name=='sldworks.exe' for _,name,_,_ in processes()),shutil.disk_usage(home).free>=50*1024**3,free_memory_bytes=variant_free_bytes,budget=deployment['memory_admission'])\n        state['held_variants']=auto_gate.held_variants(pin)\n")
    source=''.join(lines)
    compile(source,'GuardCombined.py','exec')
    return source.encode()
