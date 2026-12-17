import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import time

from KnownWer import Record
from ParallelHost import ParallelHost


def budget_value():
    return dict(schema_version=1,reserve_bytes=6*1024**3,per_worker_bytes=1024**3,
        sealed_wait_seconds=600,safety_numerator=5,safety_denominator=4,
        observations=[dict(group_peak_bytes=4*1024**3,concurrent_workers=5)])


def observe(host, entries, free=30*1024**3):
    return host.observe(entries,free_memory_bytes=free,budget=budget_value())


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))
    return Record(path)


def policy_at(directory):
    directory.mkdir(parents=True)
    policy = {}
    for name, count in (('serial', 1), ('reduced', 3), ('parallel', 5), ('expanded', 7)):
        path = directory / (name + '.json')
        policy[name] = write(path, dict(desktop_workers=count, desktop_group_size=1,
            desktop_schedule='staggered', desktop_oracle_wait_seconds=1800, verification_mode='fresh_process'))
    return policy


def batch(directory, policy, *, rung='reduced', fail=True, known=True, retry=True, repeated=False,
          no_wer=False, wrong_time=False, serial=False):
    stamp = time.time()
    capture = directory / 'NativeAttempts/job/Capture'
    capture.mkdir(parents=True)
    pid = 12345
    created = int((stamp + 11644473600) * 10000000)
    life = dict(pid=pid, created=created, phase='first', manifest_sha256='manifest', started=stamp-.1,
        ended=stamp+.1, exit_observed=True, attached=stamp if not fail else None)
    if fail:
        life.update(failure='startup rejected', unexpected_native_exit=True)
    write(capture/'first/Lifetime.json', life)
    if retry:
        write(capture/'retry/Lifetime.json', dict(life, pid=54321, created=created+20000000,
            started=stamp+1, ended=stamp+2.1, attached=stamp+1.1, failure=None, unexpected_native_exit=False))
    if repeated:
        write(capture/'repeat/Lifetime.json', dict(life, pid=33333, created=created+2500000, started=stamp+.2, ended=stamp+.3))
    report_path = directory/'WER/AppCrash_SLDWORKS.exe_fixture/Report.wer'
    report_path.parent.mkdir(parents=True)
    report_path.write_text('\n'.join(['ReportIdentifier=report-id', 'IntegratorReportIdentifier=linked-id',
        'EventTime='+str(created), 'Sig[0].Name=Application Name', 'Sig[0].Value=SLDWORKS.exe',
        'Sig[1].Name=Application Version', 'Sig[1].Value=34.4.1.1011',
        'Sig[2].Name=Fault Module Name', 'Sig[2].Value='+('sldappu.dll' if known else 'other.dll'),
        'Sig[3].Name=Exception Code', 'Sig[3].Value=c0000005',
        'Sig[4].Name=Exception Offset', 'Sig[4].Value=0000000000651a84']))
    fields = dict(AppName='SLDWORKS.exe', AppVersion='34.4.1.1011', ModuleName='sldappu.dll',
        ExceptionCode='c0000005', FaultingOffset='651a84', ProcessId=hex(pid),
        ProcessCreationTime=hex(created+1 if wrong_time else created), IntegratorReportId='linked-id')
    event = directory/'Event.xml'
    event.write_text('<Events><Event><EventData>'+''.join('<Data Name="'+k+'">'+v+'</Data>' for k,v in fields.items())+'</EventData></Event></Events>')
    write(capture/'DesktopSchedule.json', dict(status='completed' if not fail else 'failed', rejected_cases={},
        started=stamp-.2, ended=time.time()+3, cases=1))
    return (dict(name=directory.name, run=str(directory), generated_host=policy['serial' if serial else rung]),
            [directory/'MissingWER' if no_wer else directory/'WER'], [event])


def fresh(name, **options):
    directory = root/name
    policy = policy_at(directory)
    write(directory/'ParallelHostFallback.json', dict(schema_version=3, selected=policy['reduced'],
        incident_needs_repair=False, history=[]))
    entry, wer, events = batch(directory/'Run', policy, **options)
    host = ParallelHost(policy, directory, wer_roots=wer, event_files=events)
    return directory, policy, entry, host


def reload(host):
    return ParallelHost(host.policy, host.receipt.parent, wer_roots=host.wer_roots, event_files=host.event_files)


def serial_host(name, incident=True):
    directory = root/name
    policy = policy_at(directory)
    write(directory/'ParallelHostFallback.json', dict(schema_version=3, selected=policy['serial'],
        incident_needs_repair=incident, history=[]))
    host = ParallelHost(policy, directory, wer_roots=[], event_files=[])
    return directory, policy, host


def repair(host):
    directory = host.receipt.parent
    evidence = write(directory/'FixEvidence.json', dict(result='process fixture only'))
    receipt = write(directory/'Repair.json', dict(kind='host_incident_repair', owner='test-process',
        reason='fixture repair acknowledgement', previous_sha256=Record(host.receipt)['sha256'], evidence=[evidence]))
    host.repair(receipt)
    return receipt


def clean_batches(directory, policy, count, rung='serial'):
    entries = []
    for index in range(count):
        entry, _, _ = batch(directory/('Batch'+str(index)), policy, fail=False, retry=False, rung=rung)
        schedule = pathlib.Path(entry['run'])/'NativeAttempts/job/Capture/DesktopSchedule.json'
        value = json.loads(schedule.read_bytes())
        value['ended'] = time.time()
        write(schedule, value)
        entries.append(entry)
    return entries


root = pathlib.Path(sys.argv[1]).absolute()
root.mkdir()
passed = []
for name, options in (
    ('Known', {}), ('Unknown', dict(known=False)), ('Missing', dict(no_wer=True)),
    ('Repeated', dict(repeated=True)), ('FailedRetry', dict(retry=False)), ('WrongCreation', dict(wrong_time=True))):
    directory, policy, entry, host = fresh(name, **options)
    original = host.receipt.read_bytes()
    observe(host, [entry])
    assert host.fallback['selected'] == policy['reduced']
    progress = json.loads((directory/'ParallelHostProgress.json').read_bytes())
    assert len(progress.get('ignored_startup_exits', [])) == (2 if name == 'Repeated' else 1), (name, progress)
    assert host.receipt.read_bytes() == original
    host = reload(host)
    observe(host, [entry])
    assert host.receipt.read_bytes() == original
    passed.append(name)

directory, policy, host = serial_host('Promotion')
prior = host.receipt.read_bytes()
repair(host)
observe(host, [])
entries = clean_batches(directory/'Clean', policy, 12)
observe(host, entries[:11])
assert host.fallback['selected'] == policy['serial']
assert len(json.loads((directory/'ParallelHostProgress.json').read_bytes())['clean_batches']) == 11
host = reload(host)
observe(host, entries)
assert host.fallback['selected'] == policy['reduced']
assert host.fallback['kind'] == 'clean_batch_recovery'
assert len(host.fallback['evidence']['clean_batches']) == 12
assert any(p.read_bytes() == prior for p in (directory/'ParallelHostFallbackJournal').glob('*.json'))
observe(host, entries)
assert host.fallback['selected'] == policy['reduced']
passed.extend(['CleanThreshold', 'RestartAndNoDoubleCount', 'FreshProbationPerRung'])
entry, _, _ = batch(directory/'AfterRise', policy, known=False, retry=False)
schedule = pathlib.Path(entry['run'])/'NativeAttempts/job/Capture/DesktopSchedule.json'
value=json.loads(schedule.read_bytes())
value['ended'] = time.time()+4
write(schedule,value)
observe(host, [entry])
assert host.fallback['selected'] == policy['reduced']
assert json.loads((directory/'ParallelHostProgress.json').read_bytes())['ignored_startup_exits']
passed.append('ExitAfterRise')

directory, policy, host = serial_host('Incident')
observe(host, [])
entries = clean_batches(directory/'Clean', policy, 12)
observe(host, entries)
assert host.fallback['selected'] == policy['reduced'] and not host.fallback['incident_needs_repair']
assert host.fallback['history'][0]['kind']=='recorded_incident_repair'
passed.append('ProbationRecordsIncidentRepair')
directory, policy, host = serial_host('NoReceipt', incident=False)
observe(host, [])
observe(host, clean_batches(directory/'Clean', policy, 12))
assert host.fallback['selected'] == policy['reduced'] and host.fallback['repair_receipt']
passed.append('ProbationCreatesRequiredReceipt')

directory, policy, host = serial_host('BrokenStreak')
repair(host)
observe(host, [])
entries = clean_batches(directory/'Clean', policy, 12)
path=pathlib.Path(entries[5]['run'])/'NativeAttempts/job/Capture/DesktopSchedule.json'
value=json.loads(path.read_bytes()); value['status']='rejected'; write(path,value)
observe(host, entries)
assert host.fallback['selected'] == policy['serial']
assert len(json.loads((directory/'ParallelHostProgress.json').read_bytes())['clean_batches']) == 6
passed.append('RejectedBatchBreaksStreak')

directory, policy, entry, host = fresh('TamperedReport')
path=host.wer_roots[0]/'AppCrash_SLDWORKS.exe_fixture/Report.wer'
path.write_text(path.read_text().replace('34.4.1.1011','34.4.1.1012'))
observe(host, [entry]); assert host.fallback['selected'] == policy['reduced']
passed.append('SignatureVersionNotRequiredForFutureRetry')

if len(sys.argv)>2:
    source = pathlib.Path(sys.argv[2])
    original = source.read_bytes()
    live = root/'LiveCopy'; live.mkdir()
    shutil.copyfile(source, live/'ParallelHostFallback.json')
    value=json.loads(original)
    policy=json.loads(pathlib.Path(sys.argv[3]).read_bytes())['generated_host_policy']
    host=ParallelHost(policy, live)
    assert host.fallback == value
    assert (live/'ParallelHostFallback.json').read_bytes() == original
    assert source.read_bytes() == original
    print('passed current live schema three receipt read-only copy load and byte preservation')
    if len(sys.argv)>4:
        proposal=json.loads(pathlib.Path(sys.argv[4]).read_bytes())
        proposal['previous_sha256']=Record(live/'ParallelHostFallback.json')['sha256']
        request=write(live/'Reclassification.json',proposal)
        host.reclassify(request,free_memory_bytes=30*1024**3,budget=budget_value())
        assert json.loads(pathlib.Path(host.fallback['selected']['path']).read_bytes())['desktop_workers']==proposal.get('expected_workers',3)
        assert host.fallback['incident_needs_repair'] is False
        assert host.fallback['history'][0] == value
        assert source.read_bytes() == original
        print('passed current live read-only history reclassification effective workers '+str(proposal.get('expected_workers',3))+' with original incident retained')
else:
    directory, policy, host=serial_host('LegacyLoad')
    original=host.receipt.read_bytes()
    assert reload(host).receipt.read_bytes()==original
passed.append('LegacyLoad')

for name, repeated, missing, expected in (
        ('Historical',False,False,'expanded'),('HistoricalRepeated',True,False,None),
        ('HistoricalMissing',False,True,None)):
    directory,policy,entry,host=fresh(name,repeated=repeated)
    capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
    life_record=Record(capture/'first/Lifetime.json')
    drop=dict(schema_version=3,cohort='PriorDrop',selected=policy['serial'],failed_host=policy['reduced'],
        incident_needs_repair=True,evidence=dict(lifetime=life_record['path'],lifetime_sha256=life_record['sha256'],
        schedule=str(capture/'DesktopSchedule.json'),schedule_sha256=Record(capture/'DesktopSchedule.json')['sha256']),history=[])
    original=json.dumps(drop,indent=2).encode()
    host.receipt.write_bytes(original)
    host=reload(host)
    report=Record(host.wer_roots[0]/'AppCrash_SLDWORKS.exe_fixture/Report.wer')
    request=write(directory/'Reclassify.json',dict(kind='historical_host_reclassification',owner='test-owner',
        reason='reviewed historical retry',previous_sha256=Record(host.receipt)['sha256'],
        drops=[dict(lifetime=life_record,schedule=Record(capture/'DesktopSchedule.json'),
            report=report,event=Record(host.event_files[0]))]))
    if missing:
        pathlib.Path(report['path']).write_text('missing signature')
    try:
        host.reclassify(request,free_memory_bytes=30*1024**3,budget=budget_value())
    except ValueError:
        assert expected is None
        assert host.receipt.read_bytes()==original
    else:
        assert host.fallback['selected']==policy[expected]
        assert host.fallback['history'][0]==drop
        assert any(p.read_bytes()==original for p in (directory/'ParallelHostFallbackJournal').glob('*.json'))
        assert not host.fallback['incident_needs_repair']
    passed.append(name)
directory, policy, host=serial_host('ClimbAllRungs', incident=False)
write(host.receipt,dict(schema_version=3,selected=policy['reduced'],incident_needs_repair=False,history=[]))
host=reload(host)
observe(host,[])
first=clean_batches(directory/'AtThree',policy,12,rung='reduced')
observe(host,first)
assert host.fallback['selected']==policy['parallel']
assert not json.loads((directory/'ParallelHostProgress.json').read_bytes())['clean_batches']
passed.append('ThreeToFive')
second=clean_batches(directory/'AtFive',policy,12,rung='parallel')
observe(host,first+second)
assert host.fallback['selected']==policy['expanded']
passed.append('FiveToSevenInTwentyFourBatches')
third=clean_batches(directory/'AtSeven',policy,12,rung='expanded')
observe(host,third)
assert host.fallback['selected']==policy['expanded']
passed.append('NoRiseAboveSeven')
entry,_,_=batch(directory/'SevenExit',policy,rung='expanded',known=False,retry=False)
observe(host,[entry])
assert host.fallback['selected']==policy['expanded']
assert not json.loads((directory/'ParallelHostProgress.json').read_bytes())['clean_batches']
passed.append('SevenExitDropsAndResets')
entry,_,_=batch(directory/'FiveExit',policy,rung='expanded',known=False,retry=False)
observe(host,[entry])
assert host.fallback['selected']==policy['expanded']
assert not json.loads((directory/'ParallelHostProgress.json').read_bytes())['clean_batches']
passed.append('FiveExitDropsAndResets')
directory,policy,host=serial_host('MemoryRefusal',incident=False)
write(host.receipt,dict(schema_version=3,selected=policy['reduced'],incident_needs_repair=False,history=[]))
host=reload(host)
observe(host,[])
entries=clean_batches(directory/'Clean',policy,12,rung='reduced')
observe(host,entries,free=10*1024**3)
assert host.fallback['selected']==policy['reduced']
assert host.fallback['kind']=='recovery_memory_refusal'
original=host.receipt.read_bytes()
observe(host,entries,free=10*1024**3)
assert host.receipt.read_bytes()==original
observe(host,entries,free=30*1024**3)
assert host.fallback['selected']==policy['parallel']
passed.append('MemoryRefusalReevaluatesWithoutNewBatch')
directory,policy,entry,host=fresh('NonExitHistorical')
capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
life=json.loads((capture/'first/Lifetime.json').read_bytes())
life.update(unexpected_native_exit=False,native_exit_code=None,forced_stop=True)
life_record=write(capture/'first/Lifetime.json',life)
drop=dict(schema_version=3,cohort='PriorAttachment',selected=policy['reduced'],failed_host=policy['parallel'],
    incident_needs_repair=False,evidence=dict(lifetime=life_record['path'],lifetime_sha256=life_record['sha256'],
    schedule=str(capture/'DesktopSchedule.json'),schedule_sha256=Record(capture/'DesktopSchedule.json')['sha256']),history=[])
write(host.receipt,drop);host=reload(host)
request=write(directory/'NonExitReclassification.json',dict(kind='historical_host_reclassification',owner='test-owner',
    reason='confirmed owned cleanup without unexpected native exit',previous_sha256=Record(host.receipt)['sha256'],
    drops=[dict(classification='non_exit_startup_observation',lifetime=life_record,schedule=Record(capture/'DesktopSchedule.json'))]))
host.reclassify(request,free_memory_bytes=30*1024**3,budget=budget_value())
assert host.fallback['selected']==policy['expanded'] and host.fallback['history'][0]==drop
passed.append('NonExitHistoricalDropIsNotSticky')
directory,policy,entry,host=fresh('NonExitDoesNotDrop')
capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
life=json.loads((capture/'first/Lifetime.json').read_bytes())
life.update(unexpected_native_exit=False,native_exit_code=None,forced_stop=True)
write(capture/'first/Lifetime.json',life)
original=host.receipt.read_bytes()
observe(host,[entry])
assert host.receipt.read_bytes()==original and host.fallback['selected']==policy['reduced']
passed.append('NonExitObservationDoesNotDrop')
directory,policy,entry,host=fresh('FailedIntermediateRetry')
capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
life=json.loads((capture/'first/Lifetime.json').read_bytes())
life.update(pid=3333,unexpected_native_exit=False,native_exit_code=None,forced_stop=True)
write(capture/'failed-retry/Lifetime.json',life)
observe(host,[entry])
assert host.fallback['selected']==policy['reduced']
assert not json.loads((directory/'ParallelHostProgress.json').read_bytes())['clean_batches']
passed.append('FailedIntermediateRetryIsNotExempt')
directory,policy,host=serial_host('ExemptRetryProbation',incident=False)
write(host.receipt,dict(schema_version=3,selected=policy['reduced'],incident_needs_repair=False,history=[]))
host=reload(host);observe(host,[])
entries=clean_batches(directory/'Clean',policy,11,rung='reduced')
observe(host,entries)
entry,roots,events=batch(directory/'KnownCompleted',policy,rung='reduced')
host.wer_roots=roots;host.event_files=events
schedule=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture/DesktopSchedule.json'
value=json.loads(schedule.read_bytes());value['status']='completed';write(schedule,value)
observe(host,entries+[entry])
assert host.fallback['selected']==policy['parallel']
assert host.fallback['evidence']['required_batches']==12
passed.append('ExemptSuccessfulRetryCountsWithoutReset')
directory,policy,entry,host=fresh('NoAdmittedRung')
capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
life=json.loads((capture/'first/Lifetime.json').read_bytes())
life.update(unexpected_native_exit=False,native_exit_code=None,forced_stop=True)
life_record=write(capture/'first/Lifetime.json',life)
drop=dict(schema_version=3,cohort='PriorAttachment',selected=policy['reduced'],failed_host=policy['parallel'],
    incident_needs_repair=False,evidence=dict(lifetime=life_record['path'],lifetime_sha256=life_record['sha256'],
    schedule=str(capture/'DesktopSchedule.json'),schedule_sha256=Record(capture/'DesktopSchedule.json')['sha256']),history=[])
write(host.receipt,drop);host=reload(host)
request=write(directory/'NoAdmittedRungReclassification.json',dict(kind='historical_host_reclassification',owner='test-owner',
    reason='confirmed owned cleanup without unexpected native exit',previous_sha256=Record(host.receipt)['sha256'],
    drops=[dict(classification='non_exit_startup_observation',lifetime=life_record,schedule=Record(capture/'DesktopSchedule.json'))]))
host.reclassify(request,free_memory_bytes=1024**3,budget=budget_value())
assert host.fallback['selected']==policy['expanded'] and host.fallback['history'][0]==drop
assert not any(row['admitted'] for row in host.fallback['memory_admission'])
host=reload(host)
assert host.select(free_memory_bytes=1024**3,budget=budget_value())==(None,None)
assert host.select(free_memory_bytes=9*1024**3,budget=budget_value())[1]==policy['reduced']
path,selected=host.select(free_memory_bytes=30*1024**3,budget=budget_value())
assert selected==policy['expanded'] and host.fallback['selected']==policy['expanded']
passed.append('LowMemoryReclassificationKeepsEvidenceCeiling')
for name, changes, retry_changes, confirmed in (
    ('CodeZeroRecovered', {'native_exit_code':0}, {}, True),
    ('CodeOneRecovered', {'native_exit_code':1}, {}, True),
    ('OwnedSuccessfulCleanup', {}, {'forced_stop':True}, True),
    ('TimedOutStartup', {'timed_out':True}, {}, False),
    ('ResourceStoppedStartup', {'resource_stop':{'reason':'memory'}}, {}, False),
    ('ForcedStartupCleanup', {'forced_stop':True}, {}, False),
    ('MissingExitConfirmation', {'exit_observed':False}, {}, False),
    ('MissingNativeIdentity', {'created':None}, {}, False),
    ('RetryTimedOut', {}, {'timed_out':True}, True),
    ('RetryExitedUnexpectedly', {}, {'unexpected_native_exit':True}, True),
    ('RetryWrongPhase', {}, {'phase':'second'}, True),
    ('RetryWrongManifest', {}, {'manifest_sha256':'different'}, True),
    ('RetryReusesPid', {}, {'pid':12345}, True),
    ('RetryMalformedAttachment', {}, {'attached':float('nan')}, True),
    ('RetryFailedAfterAttachment', {}, {'failure':'late failure'}, True),
):
    directory,policy,entry,host=fresh(name,no_wer=True)
    capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
    for leaf, update in (('first',changes),('retry',retry_changes)):
        path=capture/leaf/'Lifetime.json'
        value=json.loads(path.read_bytes());value.update(update);write(path,value)
    before=host.receipt.read_bytes()
    observe(host,[entry])
    assert host.receipt.read_bytes()==before, name
    progress=json.loads((directory/'ParallelHostProgress.json').read_bytes())
    key='ignored_startup_exits' if confirmed else 'unconfirmed_startup_failures'
    assert len(progress.get(key, [])) == 1, (name, progress)
    if not confirmed:
        assert not progress['clean_batches']
        assert not progress.get('known_lifetimes', [])
    passed.append(name)

for name, offset in (('RepeatedAcrossJobs',0),('OutsideRepeatWindow',601),('LegacyProgressRepeat',0)):
    directory,policy,entry,host=fresh(name,no_wer=True)
    observe(host,[entry])
    original=host.receipt.read_bytes()
    host=reload(host);observe(host,[entry])
    assert host.receipt.read_bytes()==original
    if name == 'LegacyProgressRepeat':
        progress_path=directory/'ParallelHostProgress.json'
        value=json.loads(progress_path.read_bytes());value.pop('startup_exit_observations');write(progress_path,value)
        host=reload(host);observe(host,[entry])
    second,_,_=batch(directory/'Second',policy,no_wer=True)
    capture=pathlib.Path(second['run'])/'NativeAttempts/job/Capture'
    for path in capture.glob('*/Lifetime.json'):
        value=json.loads(path.read_bytes())
        for field in ('started','ended','attached'):
            if value.get(field) is not None:
                value[field]+=offset
        value['created']+=offset*10000000
        write(path,value)
    schedule=capture/'DesktopSchedule.json'
    value=json.loads(schedule.read_bytes());value['ended']+=offset;write(schedule,value)
    observe(host,[second])
    assert host.fallback['selected']==policy['reduced'], (name,host.fallback)
    progress=json.loads((directory/'ParallelHostProgress.json').read_bytes())
    assert len(progress['startup_exit_observations'])==2
    assert len(progress['ignored_startup_exits'])==2
    passed.append(name)

directory,policy,entry,host=fresh('MixedConfirmedAndInterrupted',repeated=True)
capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
path=capture/'repeat/Lifetime.json'
life=json.loads(path.read_bytes());life['resource_stop']={'reason':'memory'};write(path,life)
schedule=capture/'DesktopSchedule.json'
value=json.loads(schedule.read_bytes());value['status']='completed';write(schedule,value)
observe(host,[entry])
progress=json.loads((directory/'ParallelHostProgress.json').read_bytes())
assert len(progress['ignored_startup_exits'])==1
assert len(progress['unconfirmed_startup_failures'])==1
assert not progress['clean_batches'] and host.fallback['selected']==policy['reduced']
assert len(progress['handled_lifetimes'])==2
passed.append('MixedConfirmedAndInterrupted')

directory,policy,entry,host=fresh('HistoricalInterrupted')
capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
path=capture/'first/Lifetime.json'
life=json.loads(path.read_bytes());life['exit_observed']=False;life_record=write(path,life)
pin=life_record['path']+'#'+life_record['sha256']
drop=dict(kind='qualifying_exit',schema_version=3,cohort='PriorDrop',selected=policy['serial'],failed_host=policy['reduced'],incident_needs_repair=True,
    evidence=dict(lifetime=life_record['path'],lifetime_sha256=life_record['sha256'],handled_lifetimes=[pin],schedule=str(capture/'DesktopSchedule.json'),schedule_sha256=Record(capture/'DesktopSchedule.json')['sha256']),history=[])
write(host.receipt,drop);host=reload(host);original=host.receipt.read_bytes()
request=write(directory/'InterruptedReclassification.json',dict(kind='historical_host_reclassification',owner='test-owner',reason='must reject interrupted process',previous_sha256=Record(host.receipt)['sha256'],drops=[dict(classification='ignored_startup_exit',lifetime=life_record,schedule=Record(capture/'DesktopSchedule.json'))]))
try:
    host.reclassify(request,free_memory_bytes=30*1024**3,budget=budget_value())
except ValueError:
    assert host.receipt.read_bytes()==original
else:
    raise AssertionError('unconfirmed historical exit was reclassified')
passed.append('HistoricalInterrupted')

directory,policy,host=serial_host('InterruptedCannotPromote',incident=False)
write(host.receipt,dict(schema_version=3,selected=policy['reduced'],incident_needs_repair=False,history=[]))
host=reload(host);observe(host,[])
entries=clean_batches(directory/'Clean',policy,11,rung='reduced');observe(host,entries)
entry,_,_=batch(directory/'Interrupted',policy,rung='reduced')
capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
path=capture/'first/Lifetime.json'; life=json.loads(path.read_bytes());life['timed_out']=True;write(path,life)
schedule=capture/'DesktopSchedule.json';value=json.loads(schedule.read_bytes());value['status']='completed';write(schedule,value)
observe(host,entries+[entry])
progress=json.loads((directory/'ParallelHostProgress.json').read_bytes())
assert host.fallback['selected']==policy['reduced'] and not progress['clean_batches']
assert len(progress['unconfirmed_startup_failures'])==1
passed.append('InterruptedCannotPromote')

directory,policy,entry,host=fresh('LegacyIncorrectExemption')
capture=pathlib.Path(entry['run'])/'NativeAttempts/job/Capture'
path=capture/'first/Lifetime.json';life=json.loads(path.read_bytes());life['exit_observed']=False;record=write(path,life)
pin=record['path']+'#'+record['sha256']
progress=dict(schema_version=1,selected=policy['reduced'],activated=time.time()-10,clean_batches=[],handled_lifetimes=[pin],known_lifetimes=[pin],crashed_jobs=[],last_ended=0)
write(directory/'ParallelHostProgress.json',progress)
observe(host,[entry]);progress=json.loads((directory/'ParallelHostProgress.json').read_bytes())
assert pin not in progress['known_lifetimes'] and len(progress['unconfirmed_startup_failures'])==1
assert not progress['clean_batches'] and host.fallback['selected']==policy['reduced']
passed.append('LegacyIncorrectExemption')

assert len(passed)==51,passed
print('passed 51 filesystem recovery scenarios: '+', '.join(passed))
