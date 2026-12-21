# SPDX-License-Identifier: MIT
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from hashlib import sha256
from os import environ
from pathlib import Path
from secrets import token_hex
from tempfile import mkdtemp
from threading import Lock
from time import monotonic, sleep, time
from traceback import format_exc

from CaptureTools.Catalogue.SolidWorks.NativeSolidEnv import NativeSolidEnv
from CaptureTools.Catalogue.SolidWorks.DesktopRecovery import DesktopGroup, DesktopPhaseFailure, DesktopGroupFailure
from CaptureTools.Catalogue.SolidWorks.DesktopRetryKind import DesktopRetryKind
from CaptureTools.Catalogue.SolidWorks.CatalogueReliability import (
    DesktopCaseFailure, blocked_rows, circuit, cohort, phase_failure, retain_case_failure,
    retained_case_failures, split_canaries,
)
from CaptureTools.Catalogue.SolidWorks.SolidRecovery import (
    CAPTURE_CONTRACT_FAILURE, SolidRecovery, UNSAFE_NATIVE_EXIT,
)
from CaptureTools.Catalogue.SolidWorks.DesktopStandby import DesktopStandby
from CaptureTools.Catalogue.SolidWorks.OwnedHang import HungWindows
from Records import digest, read_record
from Sessions import write_private


def DesktopOptions(host):
    workers=host.get("desktop_workers")
    standby=host.get("desktop_standby",0)
    if type(standby) is not int or not 0<=standby<=4:
        raise ValueError("desktop standby must be 0..4")
    if workers is None:
        if {"desktop_group_size","desktop_schedule","desktop_learned_commit_margin","desktop_oracle_wait_seconds","desktop_standby"} & host.keys():
            raise ValueError("desktop catalogue options require desktop_workers")
        return None
    capability=read_record(Path(__file__).resolve().parents[3]/"InferenceGrid/Authoring/CatalogueDesktopCapability.json")
    if capability!={"schema_version":1,"capability":"solidworks_catalogue_desktop","version":1}:
        raise ValueError("unsupported catalogue desktop scheduler capability")
    size=host.get("desktop_group_size",4)
    schedule=host.get("desktop_schedule","staggered")
    if type(workers) is not int or not 1<=workers<=32 or type(size) is not int or not 1<=size<=12:
        raise ValueError("desktop workers must be 1..32 and group size 1..12")
    if schedule not in {"staggered","phased"} or host.get("verification_mode")!="fresh_process":
        raise ValueError("desktop scheduling requires fresh_process and staggered or phased")
    if 'desktop_learned_commit_margin' in host and (type(host['desktop_learned_commit_margin']) is not float or host['desktop_learned_commit_margin']!=1.10):
        raise ValueError('experimental catalogue learned commit margin must be 1.10')
    from CaptureTools.Catalogue.SolidWorks.CatalogueOracle import WaitSeconds
    WaitSeconds(host)
    HungSeconds(host)
    return workers,size,schedule


def HungSeconds(host):
    seconds=host.get('owned_hung_seconds',1200)
    if type(seconds) is not int or not 30<=seconds<=1800:
        raise ValueError('owned SOLIDWORKS hang watchdog must be 30..1800 seconds')
    return seconds


def StopCatalogueWorker(worker,capacity):
    if worker is not None:
        try:
            if worker.poll() is None:
                worker.kill()
                worker.wait(timeout=15)
        finally:
            capacity.untrack(worker,representative=False)
            worker.close()


class CatalogueDesktop:
    def __init__(self,root,host,capacity):
        from EncoderRoundTrip.DesktopSession import executable
        self.exe=executable()
        if self.exe!=Path(host["executable"]).resolve(strict=True):
            raise ValueError("catalogue host differs from registered desktop executable")
        self.root=root
        self.host=host
        self.capacity=capacity
        self.next_launch=0.0
        self.campaign=token_hex(24)
        self.hung_seconds=HungSeconds(host)
        self.hang_lock=Lock()
        self.hung={}
        self.hang_spans=[]
        self.held_for=()
        self.native_command=[str(self.exe)]
        self.worker_script=Path(__file__).with_name("RunRetainedSolid.ps1")
        self.standby=DesktopStandby(self,host.get("desktop_standby",0))

    def observe_hang(self,cad,created):
        windows=HungWindows(cad.pid)
        now=monotonic()
        observed=time()
        with self.hang_lock:
            previous=self.hung.pop(cad.pid,{})
            current={}
            for window in windows:
                handle=window['handle']
                span=previous.get(handle)
                if span is None:
                    span={'pid':cad.pid,'created':created,'handle':handle,'first':now,'hung_from':observed}
                    self.hang_spans.append(span)
                span['last']=observed
                current[handle]=span
                window['seconds']=now-span['first']
            if current:
                self.hung[cad.pid]=current
            self.hang_spans=[span for span in self.hang_spans if observed-span['last']<900]
        if not windows:
            return None
        windows.sort(key=lambda window:window['seconds'],reverse=True)
        return {'pid':cad.pid,'created':created,'seconds':windows[0]['seconds'],'threshold_seconds':self.hung_seconds,
            'hung_window_count':len(windows),'windows':windows[:8]}

    def release_hang(self,pid):
        with self.hang_lock:
            self.hung.pop(pid,None)

    def sibling_hangs(self,pid,since,until):
        blockers={}
        with self.hang_lock:
            for span in self.hang_spans:
                overlap=min(until,span['last'])-max(since,span['hung_from'])
                owner=(span['pid'],span['created'])
                if span['pid']!=pid and overlap>=30 and overlap>blockers.get(owner,{}).get('overlap_seconds',0):
                    blockers[owner]={'pid':span['pid'],'created':span['created'],'handle':span['handle'],
                        'hung_from':span['hung_from'],'hung_until':span['last'],'overlap_seconds':overlap}
        return list(blockers.values())

    def launch_delay(self):
        with self.hang_lock:
            hung=tuple(sorted(self.hung))
        if hung!=self.held_for:
            self.held_for=hung
            self.capacity.phase_event('hung_owned_launch_hold' if hung else 'hung_owned_launch_release','',pids=list(hung))
        return 1.0 if hung else max(0.0,self.next_launch-monotonic())

    def start_native(self, commit_limit=None, *, folder, streams):
        from EncoderRoundTrip.DesktopProcess import DesktopProcess
        from CaptureTools.Catalogue.SolidWorks.StartupEvidence import BoundedStream
        self.next_launch=monotonic()+1.0
        streams.extend([BoundedStream(folder/'NativeStdout.log'), BoundedStream(folder/'NativeStderr.log')])
        try:
            return DesktopProcess(self.native_command,self.exe.parent,allow_descendants=True,
                stdout=streams[0].writer,stderr=streams[1].writer,
                environment=NativeSolidEnv(self.host),commit_limit_bytes=commit_limit)
        finally:
            for stream in streams:
                stream.writer.close()

    def launch(self, folder, streams, assignment, author_created):
        delay=self.launch_delay()
        if delay:
            return None,delay
        limit=self.capacity.native_commit_limit()
        if self.standby.target:
            entry,waiting=self.standby.take(author_created,limit)
            if entry is not None:
                assignment.update(prestarted=True,idle_seconds=monotonic()-entry.ready)
                streams.extend(entry.streams)
                return (time(),entry.process),0
            if waiting:
                assignment.setdefault("wait_started",monotonic())
                return None,.25
        return (time(),self.start_native(limit, folder=folder, streams=streams)),0

    def phase(self,manifest,phase,count):
        from EncoderRoundTrip.DesktopProcess import DesktopProcess
        from EncoderRoundTrip.DesktopSession import stop_owned
        from ApplicationWorkers.WindowsIdentity import creation_time
        folder=Path(mkdtemp(prefix=phase+'-',dir=self.root))
        nonce=token_hex(24)
        pin=sha256(manifest.read_bytes()).hexdigest()
        operation="author" if phase=="first" else "reopen"
        life={"phase":phase,"operation":operation,"manifest_sha256":pin,"nonce":nonce,"planned_retained_documents":count}
        assignment={"prestarted":False,"idle_seconds":0.0}
        failure=None
        result=None
        streams=[]
        startup_failure=None
        author_created=None
        if self.standby.target and phase=="second":
            output=Path(read_record(manifest)["cases"][0]["output"])
            author_created=read_record(output/"first-owner.json")["created"]
        launch=partial(self.launch,folder,streams,assignment,author_created)
        with self.capacity.admit_phase(manifest,phase,launch,file_count=count) as (started,cad):
            wait_started=assignment.pop("wait_started",None)
            life.update(pid=cad.pid,started=started,process_commit_limit_bytes=cad.commit_limit_bytes,
                standby_wait_seconds=monotonic()-wait_started if wait_started is not None else 0.0,
                standby_pool_size=self.standby.target,**assignment)
            worker=None
            registration_end=None
            try:
                created=int(creation_time(cad.handle).split(":",1)[1])
                life["created"]=created
                life["process_started"]=(created-116444736000000000)/10_000_000
                life["session_directory"]=str(folder)
                self.capacity.track(cad,"work")
                shell=Path(environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
                command=[str(shell),"-NoProfile","-NonInteractive","-STA","-ExecutionPolicy","Bypass","-File",str(self.worker_script),
                    "-CasePath",str(manifest),"-OutputDirectory",str(manifest.parent),"-SessionDirectory",str(folder),
                    "-InteropAssembly",self.host["interop_assembly"],"-ExecutablePath",str(self.exe),
                    "-OwnedPid",str(cad.pid),"-OwnedCreated",str(created),"-Campaign",self.campaign,"-Nonce",nonce,"-Phase",phase]
                with (folder/"Worker.log").open("xb") as log:
                    worker=DesktopProcess(command,Path(__file__).resolve().parents[5],stdout=log,
                        environment=NativeSolidEnv(self.host))
                    self.capacity.track(worker,"worker")
                    deadline=monotonic()+self.host.get("phase_seconds",2400)
                    marker=folder/"Attached.json"
                    next_hang_check=0.0
                    while worker.poll() is None and cad.poll() is None and monotonic()<deadline:
                        resource=self.capacity.resource_failure(cad)
                        if resource is not None:
                            life['resource_stop']=resource
                            raise RuntimeError('catalogue owned native resource protection stopped phase')
                        if marker.exists() and "attached" not in life:
                            attached=read_record(marker)
                            if attached["pid"]!=cad.pid or attached["nonce"]!=nonce or attached["created"]!=created:
                                raise ValueError("catalogue phase attachment identity differs")
                            life.update(attached=time(),created=attached["created"])
                            self.capacity.attached(cad)
                        if "attached" in life and monotonic()>=next_hang_check:
                            next_hang_check=monotonic()+1.0
                            hang=self.observe_hang(cad,created)
                            if hang is not None and hang['seconds']>=self.hung_seconds:
                                life.update(owned_hung=hang,unexpected_native_exit=False,native_exit_code=None,
                                    worker_exit_code=worker.poll(),timed_out=False)
                                with self.capacity.condition:
                                    self.capacity.phase_event('owned_hung_stop',str(manifest),pid=cad.pid,seconds=hang['seconds'])
                                raise RuntimeError(f"catalogue {phase} owned SOLIDWORKS UI hung; inspect {folder}")
                        sleep(.1)
                    registration_end=time()
                    resource=self.capacity.resource_failure(cad)
                    if resource is not None:
                        life['resource_stop']=resource
                        raise RuntimeError('catalogue owned native resource protection stopped phase')
                    if marker.exists() and "attached" not in life:
                        attached=read_record(marker)
                        if attached["pid"]!=cad.pid or attached["nonce"]!=nonce or attached["created"]!=created:
                            raise ValueError("catalogue phase attachment identity differs")
                        life.update(attached=time(),created=attached["created"])
                        self.capacity.attached(cad)
                    if worker.poll()!=0 or cad.poll() is not None or monotonic()>=deadline:
                        life.update(unexpected_native_exit=cad.poll() is not None,native_exit_code=cad.poll(),
                            worker_exit_code=worker.poll(),timed_out=monotonic()>=deadline)
                        raise RuntimeError(f"catalogue {phase} native worker failed; inspect {folder}")
                    result=read_record(folder/"Native.json")
                    if result["pid"]!=cad.pid or result["nonce"]!=nonce or "attached" not in life or sha256(manifest.read_bytes()).hexdigest()!=pin or result["documents_at_stop"]>count:
                        raise ValueError("catalogue phase response identity differs")
            except Exception as error:
                if registration_end is None:
                    registration_end=time()
                failure=error
                result=None
                life["failure"]=str(error)
                if not isinstance(error,ValueError):
                    resource=self.capacity.resource_failure(cad,failed=True)
                    if resource is not None:
                        life['resource_stop']=resource
            finally:
                if failure is not None and 'attached' not in life:
                    try:
                        from CaptureTools.Catalogue.SolidWorks.StartupEvidence import observe_exit
                        startup_failure=observe_exit(cad,started)
                    except Exception as error:
                        life['startup_evidence_error']=str(error)
                try:
                    try:
                        resource=self.capacity.resource_failure(cad)
                        if resource is not None:
                            life['resource_stop']=resource
                            if failure is None:
                                failure=RuntimeError('catalogue owned native resource protection stopped phase')
                                life['failure']=str(failure)
                            result=None
                    except Exception as error:
                        if failure is None:
                            failure=error
                            life['failure']=str(error)
                        life['resource_monitor_error']=str(error)
                        result=None
                    StopCatalogueWorker(worker,self.capacity)
                except Exception as cleanup:
                    life["worker_cleanup_failure"] = f"{type(cleanup).__name__}: {cleanup}"[:2048]
                    self.capacity.block_launches(cleanup)
                    result = None
                finally:
                    try:
                        if "attached" not in life and failure is not None:
                            try:
                                blockers=self.sibling_hangs(cad.pid,started,registration_end)
                                if blockers:
                                    life['blocked_by_hung_owned']=blockers
                            except Exception as diagnostic:
                                life['hang_diagnostic_error']=str(diagnostic)
                        stop_owned(cad,folder,life,self.capacity,representative=result is not None,
                            on_unconfirmed=self.capacity.block_launches)
                    except Exception as cleanup:
                        life["native_cleanup_failure"] = f"{type(cleanup).__name__}: {cleanup}"[:2048]
                        self.capacity.block_launches(cleanup)
                    finally:
                        self.release_hang(cad.pid)
                    if failure is not None:
                        try:
                            primary = phase_failure(manifest, phase, life["pid"])
                            if primary is not None:
                                life["primary_case_failure"] = primary
                        except (OSError, ValueError, KeyError, TypeError) as diagnostic:
                            life["primary_timing_error"] = f"{type(diagnostic).__name__}: {diagnostic}"[:2048]
                        write_private(folder/"Lifetime.json",life)
                    if "worker_cleanup_failure" in life or "native_cleanup_failure" in life:
                        write_private(folder/"Lifetime.json",life)
                        raise SolidRecovery(UNSAFE_NATIVE_EXIT,
                            f"catalogue owned cleanup could not be established; inspect {folder}") from failure
            self.capacity.phase_finished(manifest,phase,failure is None and result is not None)
        try:
            for stream in streams:
                stream.thread.join(timeout=0.25)
            from shutil import copyfile
            snapshots = {}
            for stream, name in zip(streams, ('stdout', 'stderr'), strict=True):
                target = folder / ('NativeStdout.log' if name == 'stdout' else 'NativeStderr.log')
                snapshot = stream.snapshot()
                if stream.path != target:
                    snapshot['original_path'] = str(stream.path)
                    if snapshot['complete'] and stream.path.is_file():
                        copyfile(stream.path, target)
                snapshots[name] = snapshot
            write_private(folder/'NativeStreams.json', snapshots)
            if startup_failure is not None:
                from CaptureTools.Catalogue.SolidWorks.StartupEvidence import record_exit
                record_exit(folder,startup_failure)
        except Exception as error:
            life['startup_evidence_error']=str(error)
            try:
                write_private(folder/'Lifetime.json',life)
            except Exception:
                pass
        if failure is not None:
            if isinstance(failure,ValueError):
                raise failure
            primary = life.get("primary_case_failure")
            log = ""
            worker_detail = ""
            if (folder/"Worker.log").is_file():
                with (folder/"Worker.log").open("rb") as stream:
                    log = stream.read(1024 * 1024).decode("utf-8", errors="replace")
            detail = folder/"WorkerFailure.txt"
            if detail.is_file() and not detail.is_symlink() and not detail.is_junction():
                try:
                    with detail.open("rb") as stream:
                        worker_detail = stream.read(1024 * 1024).decode("utf-8", errors="replace")
                except OSError as diagnostic:
                    life["worker_failure_read_error"] = str(diagnostic)[:2048]
            if "primary_timing_error" in life:
                raise SolidRecovery(CAPTURE_CONTRACT_FAILURE,
                    f"invalid catalogue primary failure evidence; inspect {folder}") from failure
            retry_evidence = primary["primary"] if primary is not None else log + "\n" + worker_detail
            kind=(life['resource_stop']['reason'] if life.get('resource_stop') is not None and life.get('exit_observed') is True
                else DesktopRetryKind(life,retry_evidence))
            if kind is not None:
                from CaptureTools.Catalogue.SolidWorks.CatalogueBackoff import record_backoff
                life['retry_kind']=kind
                if kind=='blocked_by_hung_owned':
                    life['native_retry_backoff']={'reason':kind,'operation':operation,'delay_seconds':0,
                        'held_by':'hung_owned_launch_hold'}
                else:
                    record_backoff(self.capacity,life)
                write_private(folder/'Lifetime.json',life)
                raise DesktopPhaseFailure(folder,life) from failure
            write_private(folder/"Lifetime.json",life)
            if primary is not None and life.get("exit_observed") is True:
                raise DesktopCaseFailure(folder, primary) from failure
            diagnostic = (worker_detail or log).strip()[:4096]
            raise SolidRecovery(CAPTURE_CONTRACT_FAILURE,
                f"unclassified catalogue native failure; inspect {folder}\n{diagnostic}") from failure
        if not life.get("forced_stop") or life.get("exit_observed") is not True:
            raise ValueError("retained catalogue phase lacks confirmed owned force-stop")
        for item in result["retained_documents"]:
            if sha256(Path(item["path"]).read_bytes()).hexdigest()!=item["sha256"]:
                raise ValueError("retained native bytes changed during owned stop")
        for item in result.get("reopen_copies",[]):
            if any(sha256(Path(item[key]).read_bytes()).hexdigest()!=item["sha256"] for key in ("source_path","copy_path")):
                raise ValueError("saved or copied bytes changed during verifier stop")
        owner={"phase":phase,"pid":life["pid"],"created":life["created"],
            "owned_process_exit_observed":True,"forced_owned_cleanup":True,"lifetime":life,
            "exit_method":"owned_force_stop","manifest_sha256":pin}
        write_private(folder/(phase+"-owner.json"),owner)
        write_private(folder/(phase+"-native.json"),result)
        return folder


def ReopenCount(case):
    program=case["options"].get("program")
    return 2+len(program["edits"])+len(program["variants"]) if program else 6+len(case["parameters"])


def RetainedCount(rows,phase):
    if phase=="first":
        return 1+len(rows)
    return 1+sum(ReopenCount(read_record(Path(row["configuration"]))) for row in rows)


def InitialRequirements(author_count,reopen_count):
    from EncoderRoundTrip.DesktopCapacity import MEMORY_RESERVE,startup_estimates,workload_key
    estimates=[startup_estimates(workload_key(operation,count))
               for operation,count in (("author",author_count),("reopen",reopen_count))]
    return tuple(MEMORY_RESERVE+max(values) for values in zip(*estimates))


def PlanDesktopGroups(root,manifest,size,canaries=()):
    from EncoderRoundTrip.DesktopCapacity import MEMORY_RESERVE,memory_status
    memory=memory_status()
    def fits(rows):
        rss,commit=InitialRequirements(RetainedCount(rows,"first"),RetainedCount(rows,"second"))
        return memory["available_physical_bytes"]>=rss and memory["available_commit_bytes"]>=commit
    partitions=[]
    isolated = {row["configuration"] for row in canaries}
    for row in [*canaries, *(row for row in manifest["cases"] if row["configuration"] not in isolated)]:
        recipe=read_record(Path(row["configuration"]))["recipe"]
        candidates = () if row["configuration"] in isolated else partitions[len(canaries):]
        for rows,recipes in candidates:
            if len(rows)<size and recipe not in recipes and fits([*rows,row]):
                rows.append(row)
                recipes.add(recipe)
                break
        else:
            if not fits([row]):
                write_private(root/"DesktopGroupPlan.json",{"status":"refused","headroom":memory,
                    "reserve_bytes":MEMORY_RESERVE,"reason":"one catalogue case cannot fit initial verifier admission"})
                raise ValueError("one catalogue case cannot fit initial native memory/commit headroom")
            partitions.append(([row],{recipe}))
    groups=[]
    for index,(rows,_) in enumerate(partitions):
        path=root/(f"DesktopGroup{index}.json")
        write_private(path,{"schema":1,"cases":rows})
        groups.append((path,rows))
    write_private(root/"DesktopGroupPlan.json",{"status":"planned","headroom":memory,"reserve_bytes":MEMORY_RESERVE,
        "requested_group_size":size,"groups":[{"manifest":path.name,"cases":len(rows),
            "is_canary": rows[0]["configuration"] in isolated,
            "author_documents":RetainedCount(rows,"first"),"verifier_documents":RetainedCount(rows,"second")} for path,rows in groups]})
    return groups


def RecoverLateSiblings(group, failure):
    case_pin = failure.primary["case_pin"]
    rows = [row for row in group.rows if digest(read_record(row["configuration"])) != case_pin]
    if len(rows) != len(group.rows) - 1:
        raise ValueError("catalogue deterministic failure does not identify one admitted case")
    if not rows:
        return None
    group.archive("first")
    path = group.path.with_name("DesktopRetry" + digest(rows)[:16] + ".json")
    write_private(path, {"schema": 1, "cases": rows})
    return DesktopGroup(group.session, (path, rows), group.retained_count)

def RunDesktopPhases(prepared,host,WaitCheck=None,*,checkpoints=None):
    from CaptureTools.Catalogue.SolidWorks.CatalogueOracle import CatalogueOracle
    from CaptureTools.Catalogue.SolidWorks.CatalogueCommitCapacity import CatalogueCommitCapacity
    workers,size,schedule=DesktopOptions(host)
    root=prepared["manifest"].parent
    began=time()
    manifest=read_record(prepared["manifest"])
    pending = manifest if checkpoints is None else {
        **manifest,
        "cases": [
            row for row in manifest["cases"]
            if digest(read_record(row["configuration"])) not in checkpoints.reused
        ],
    }
    known = set()
    if checkpoints is not None:
        known = {
            cohort(row) for row in manifest["cases"]
            if (report := checkpoints.reports.get(digest(read_record(row["configuration"]))))
            and "native_rejection" not in report
        }
    rejected = {}
    circuits = retained_case_failures(checkpoints, manifest["cases"], rejected)
    pending = {**pending, "cases": blocked_rows(pending["cases"], circuits, rejected)}
    canaries, _ = split_canaries(pending["cases"], known)
    groups = []
    capacity=None
    completed=False
    admitted = []
    admitted_evidence = []
    if checkpoints is not None:
        for row in manifest["cases"]:
            case = digest(read_record(row["configuration"]))
            report = checkpoints.reports.get(case, {})
            if "native_rejection" in report:
                rejected[row["configuration"]] = report["native_rejection"]
    try:
        if not pending["cases"]:
            completed = True
            return rejected
        with CatalogueOracle(prepared,host,WaitCheck) as lock_wait:
            groups=PlanDesktopGroups(root,pending,size,canaries)
            with CatalogueCommitCapacity(root,workers,enabled=schedule=="staggered",
                experimental=host.get('desktop_learned_commit_margin')==1.10) as capacity:
                session=CatalogueDesktop(root,host,capacity)
                recoveries=[DesktopGroup(session,group,RetainedCount) for group in groups]
                def run_phase(group, phase, probe=False):
                    try:
                        group.run(phase)
                    except DesktopCaseFailure as error:
                        retain_case_failure(checkpoints, error, group.path, cohort_blocker=probe)
                        raise
                    except DesktopGroupFailure as error:
                        if checkpoints is not None:
                            checkpoints.seal(group, exhausted=str(error))
                        raise
                    if phase == "second" and checkpoints is not None:
                        checkpoints.seal(group)

                def chain(group, probe=False):
                    try:
                        run_phase(group, "first", probe)
                        run_phase(group, "second", probe)
                    finally:
                        capacity.phase_cancel(group.path)

                def record_admitted(groups):
                    for group in groups:
                        admitted.append(group.path.name)
                        admitted_evidence.append({
                            "manifest": group.path.name,
                            "sha256": sha256(group.path.read_bytes()).hexdigest(),
                            "case_count": len(group.rows),
                        })

                def collect(futures, *, recover=False, resubmit=None):
                    finished, survivors, errors = [], [], []
                    while futures:
                        future = next(as_completed(futures))
                        group = futures.pop(future)
                        try:
                            future.result()
                        except DesktopCaseFailure as error:
                            capacity.phase_cancel(group.path)
                            replacement = RecoverLateSiblings(group, error) if recover else None
                            for row in group.rows:
                                if digest(read_record(row["configuration"])) == error.primary["case_pin"]:
                                    rejected[row["configuration"]] = str(error)
                            if replacement is not None:
                                if resubmit is not None and not errors:
                                    record_admitted([replacement])
                                    futures[resubmit(replacement)] = replacement
                                else:
                                    survivors.append(replacement)
                        except DesktopGroupFailure as error:
                            capacity.phase_cancel(group.path)
                            for row in group.rows:
                                rejected[row["configuration"]] = str(error)
                        except Exception as error:
                            capacity.phase_cancel(group.path)
                            if isinstance(error, SolidRecovery) and error.status == CAPTURE_CONTRACT_FAILURE:
                                failure = f"desktop native capture: {type(error).__name__}: {error}\n{format_exc()}"
                                for row in group.rows:
                                    rejected[row["configuration"]] = failure
                            else:
                                errors.append(error)
                        else:
                            finished.append(group)
                    if errors:
                        raise errors[0]
                    return finished, survivors

                with session.standby, ThreadPoolExecutor(max_workers=workers) as pool:
                    probes = recoveries[:len(canaries)]
                    remainder = recoveries[len(canaries):]
                    record_admitted(probes)
                    collect({pool.submit(chain, group, True): group for group in probes})
                    circuits.update(retained_case_failures(checkpoints, manifest["cases"], rejected))
                    for group in probes:
                        row = group.rows[0]
                        case = read_record(row["configuration"])
                        pin = digest(case)
                        if checkpoints is None and row["configuration"] not in rejected:
                            from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import verify_case

                            proof = verify_case(case, Path(row["output"]))
                        else:
                            proof = {} if checkpoints is None else checkpoints.reports.get(pin, {})
                        failure = rejected.get(row["configuration"], proof.get("native_rejection"))
                        if failure is not None:
                            key = cohort(row)
                            witness = proof.get("desktop_checkpoint", {}).get("sha256", group.path.name)
                            circuits.setdefault(key, circuit(pin, key, failure, witness))
                            rejected[row["configuration"]] = failure
                        elif not proof:
                            raise ValueError("catalogue canary lacks canonical qualification evidence")
                    if circuits:
                        ready = []
                        for group in remainder:
                            rows = blocked_rows(group.rows, circuits, rejected)
                            if rows:
                                if len(rows) != len(group.rows):
                                    path = group.path.with_name(group.path.stem + "Admitted.json")
                                    write_private(path, {"schema": 1, "cases": rows})
                                    ready.append(DesktopGroup(session, (path, rows), RetainedCount))
                                else:
                                    ready.append(group)
                        remainder = ready
                    if schedule == "staggered":
                        record_admitted(remainder)
                        collect(
                            {pool.submit(chain, group): group for group in remainder},
                            recover=True, resubmit=lambda group: pool.submit(chain, group),
                        )
                    else:
                        while remainder:
                            verifier_groups = []
                            while remainder:
                                record_admitted(remainder)
                                verified, remainder = collect({
                                    pool.submit(run_phase, group, "first"): group for group in remainder
                                }, recover=True)
                                verifier_groups.extend(verified)
                            _, remainder = collect({
                                pool.submit(run_phase, group, "second"): group for group in verifier_groups
                            }, recover=True)
        completed=True
        return rejected
    finally:
        if root.is_dir() and root.resolve(strict=True)==root and not root.is_symlink() and not root.is_junction():
            write_private(root/"DesktopSchedule.json",{"started":began,"ended":time(),"wall_seconds":time()-began,
            "status":("partial" if rejected else "completed") if completed else "failed","rejected_cases":rejected,"cohort_circuits":circuits,"admitted_group_manifests":admitted,"admitted_group_evidence":admitted_evidence,"lock_wait_seconds":locals().get("lock_wait"),
            "walltime_scope":"group preparation, admission, startup, native work and owned cleanup",
                "workers":workers,"standby_pool_size":host.get("desktop_standby",0),
                "group_size":size,"schedule":schedule,"cases":len(manifest["cases"]),
                "checkpoint_cases_reused": len(checkpoints.reused) if checkpoints is not None else 0,
            "groups":[{"manifest":path.name,"sha256":sha256(path.read_bytes()).hexdigest(),"case_count":len(rows)} for path,rows in groups],
            "utilization":getattr(capacity,"summary",None)})
