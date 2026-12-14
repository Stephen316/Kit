# SPDX-License-Identifier: MIT
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from os import environ
from pathlib import Path
from secrets import token_hex
from tempfile import mkdtemp
from threading import Lock
from time import monotonic, sleep, time

from CaptureTools.Catalogue.SolidWorks.NativeSolidEnv import NativeSolidEnv
from CaptureTools.Catalogue.SolidWorks.DesktopRecovery import DesktopGroup, DesktopPhaseFailure, DesktopGroupFailure
from CaptureTools.Catalogue.SolidWorks.DesktopRetryKind import DesktopRetryKind
from Records import digest, read_record
from Sessions import write_private


def DesktopOptions(host):
    workers=host.get("desktop_workers")
    if workers is None:
        if {"desktop_group_size","desktop_schedule","desktop_learned_commit_margin","desktop_oracle_wait_seconds"} & host.keys():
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
    return workers,size,schedule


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
        self.launch_lock=Lock()
        self.next_launch=0.0
        self.campaign=token_hex(24)

    def launch(self,folder,streams):
        from EncoderRoundTrip.DesktopProcess import DesktopProcess
        from CaptureTools.Catalogue.SolidWorks.StartupEvidence import BoundedStream
        with self.launch_lock:
            delay=self.next_launch-monotonic()
            if delay>0:
                return None,delay
            self.next_launch=monotonic()+1.0
            streams.extend([BoundedStream(folder/'NativeStdout.log'),BoundedStream(folder/'NativeStderr.log')])
            try:
                return (time(),DesktopProcess([str(self.exe)],self.exe.parent,allow_descendants=True,
                    stdout=streams[0].writer,stderr=streams[1].writer,
                    environment=NativeSolidEnv(self.host),commit_limit_bytes=self.capacity.native_commit_limit())),0
            finally:
                for stream in streams:
                    stream.writer.close()

    def phase(self,manifest,phase,count):
        from EncoderRoundTrip.DesktopProcess import DesktopProcess
        from EncoderRoundTrip.DesktopSession import stop_owned
        from ApplicationWorkers.WindowsIdentity import creation_time
        folder=Path(mkdtemp(prefix=phase+'-',dir=self.root))
        nonce=token_hex(24)
        pin=sha256(manifest.read_bytes()).hexdigest()
        operation="author" if phase=="first" else "reopen"
        life={"phase":phase,"operation":operation,"manifest_sha256":pin,"nonce":nonce,"planned_retained_documents":count}
        failure=None
        result=None
        streams=[]
        startup_failure=None
        # the admission callback must retain output in this exact attempt directory
        with self.capacity.admit_phase(manifest,phase,lambda: self.launch(folder,streams),file_count=count) as (started,cad):
            life.update(pid=cad.pid,started=started,process_commit_limit_bytes=cad.commit_limit_bytes)
            worker=None
            try:
                created=int(creation_time(cad.handle).split(":",1)[1])
                life["created"]=created
                self.capacity.track(cad,"work")
                shell=Path(environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
                script=Path(__file__).with_name("RunRetainedSolid.ps1")
                command=[str(shell),"-NoProfile","-NonInteractive","-STA","-ExecutionPolicy","Bypass","-File",str(script),
                    "-CasePath",str(manifest),"-OutputDirectory",str(manifest.parent),"-SessionDirectory",str(folder),
                    "-InteropAssembly",self.host["interop_assembly"],"-ExecutablePath",str(self.exe),
                    "-OwnedPid",str(cad.pid),"-OwnedCreated",str(created),"-Campaign",self.campaign,"-Nonce",nonce,"-Phase",phase]
                with (folder/"Worker.log").open("xb") as log:
                    worker=DesktopProcess(command,Path(__file__).resolve().parents[5],stdout=log,
                        environment=NativeSolidEnv(self.host))
                    self.capacity.track(worker,"worker")
                    deadline=monotonic()+self.host.get("phase_seconds",2400)
                    marker=folder/"Attached.json"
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
                        sleep(.1)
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
                finally:
                    stop_owned(cad,folder,life,self.capacity,representative=result is not None,
                        on_unconfirmed=self.capacity.block_launches)
            self.capacity.phase_finished(manifest,phase,failure is None and result is not None)
        try:
            for stream in streams:
                stream.thread.join(timeout=0.25)
            write_private(folder/'NativeStreams.json',{'stdout':streams[0].snapshot(),'stderr':streams[1].snapshot()})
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
            log=(folder/'Worker.log').read_text(errors='replace') if (folder/'Worker.log').exists() else ''
            kind=(life['resource_stop']['reason'] if life.get('resource_stop') is not None and life.get('exit_observed') is True
                else DesktopRetryKind(life,log))
            if kind is not None:
                from CaptureTools.Catalogue.SolidWorks.CatalogueBackoff import record_backoff
                life['retry_kind']=kind
                record_backoff(self.capacity,life)
                write_private(folder/'Lifetime.json',life)
                raise DesktopPhaseFailure(folder,life) from failure
            raise RuntimeError(str(failure)) from failure
        if not life.get("forced_stop") or life.get("exit_observed") is not True:
            raise ValueError("retained catalogue phase lacks confirmed owned force-stop")
        for item in result["retained_documents"]:
            if sha256(Path(item["path"]).read_bytes()).hexdigest()!=item["sha256"]:
                raise ValueError("retained native bytes changed during owned stop")
        owner={"phase":phase,"pid":life["pid"],"created":life["created"],
            "owned_process_exit_observed":True,"forced_owned_cleanup":True,"lifetime":life,
            "exit_method":"owned_force_stop","manifest_sha256":pin}
        write_private(folder/(phase+"-owner.json"),owner)
        write_private(folder/(phase+"-native.json"),result)
        return folder


def RetainedCount(rows,phase):
    if phase=="first":
        return 1+len(rows)
    count=1
    for row in rows:
        case=read_record(Path(row["configuration"]))
        program=case["options"].get("program")
        count+=2+len(program["edits"])+len(program["variants"]) if program else 6+len(case["parameters"])
    return count


def PlanDesktopGroups(root,manifest,size):
    from EncoderRoundTrip.DesktopCapacity import MEMORY_RESERVE,memory_status,startup_estimates,workload_key
    memory=memory_status()
    def fits(rows):
        for phase,operation in (("first","author"),("second","reopen")):
            rss,commit=startup_estimates(workload_key(operation,RetainedCount(rows,phase)))
            if memory["available_physical_bytes"]<MEMORY_RESERVE+rss or memory["available_commit_bytes"]<MEMORY_RESERVE+commit:
                return False
        return True
    partitions=[]
    for row in manifest["cases"]:
        recipe=read_record(Path(row["configuration"]))["recipe"]
        for rows,recipes in partitions:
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
            "author_documents":RetainedCount(rows,"first"),"verifier_documents":RetainedCount(rows,"second")} for path,rows in groups]})
    return groups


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
    groups=[]
    capacity=None
    completed=False
    rejected = {}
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
            groups=PlanDesktopGroups(root,pending,size)
            with CatalogueCommitCapacity(root,workers,enabled=schedule=="staggered",
                experimental=host.get('desktop_learned_commit_margin')==1.10) as capacity:
                session=CatalogueDesktop(root,host,capacity)
                recoveries=[DesktopGroup(session,group,RetainedCount) for group in groups]
                def run_phase(group, phase):
                    try:
                        group.run(phase)
                    except DesktopGroupFailure as error:
                        if checkpoints is not None:
                            checkpoints.seal(group, exhausted=str(error))
                        raise
                    if phase == "second" and checkpoints is not None:
                        checkpoints.seal(group)

                def chain(group):
                    try:
                        run_phase(group, "first")
                        run_phase(group, "second")
                    finally:
                        capacity.phase_cancel(group.path)
                def collect(futures):
                    errors=[]
                    for future,group in futures:
                        try:
                            future.result()
                        except DesktopGroupFailure as error:
                            for row in group.rows:
                                rejected[row['configuration']]=str(error)
                        except Exception as error:
                            errors.append(error)
                    if errors:
                        raise errors[0]
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    if schedule=="staggered":
                        collect([(pool.submit(chain,group),group) for group in recoveries])
                    else:
                        collect([(pool.submit(run_phase,group,"first"),group) for group in recoveries])
                        collect([(pool.submit(run_phase,group,"second"),group) for group in recoveries
                            if not any(row['configuration'] in rejected for row in group.rows)])
        completed=True
        return rejected
    finally:
        if root.is_dir() and root.resolve(strict=True)==root and not root.is_symlink() and not root.is_junction():
            write_private(root/"DesktopSchedule.json",{"started":began,"ended":time(),"wall_seconds":time()-began,
            "status":("partial" if rejected else "completed") if completed else "failed","rejected_cases":rejected,"lock_wait_seconds":locals().get("lock_wait"),
            "walltime_scope":"group preparation, admission, startup, native work and owned cleanup",
                "workers":workers,"group_size":size,"schedule":schedule,"cases":len(manifest["cases"]),
                "checkpoint_cases_reused": len(checkpoints.reused) if checkpoints is not None else 0,
            "groups":[{"manifest":path.name,"sha256":sha256(path.read_bytes()).hexdigest(),"case_count":len(rows)} for path,rows in groups],
            "utilization":getattr(capacity,"summary",None)})
