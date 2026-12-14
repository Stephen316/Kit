# SPDX-License-Identifier: MIT
from contextlib import contextmanager
import math
from threading import local

from CaptureTools.Catalogue.SolidWorks.CatalogueCapacity import CatalogueCapacity
from EncoderRoundTrip.DesktopCapacity import MEMORY_RESERVE, REPRESENTATIVE_WORK_SAMPLES, process_counters, startup_estimates, workload_key
from NativeAcceptance.Records import WriteJson


class CatalogueCommitCapacity(CatalogueCapacity):
    def __init__(self,output,ceiling,*,enabled=True,experimental=False,pressure_reserve_bytes=MEMORY_RESERVE):
        if type(pressure_reserve_bytes) is not int or pressure_reserve_bytes<MEMORY_RESERVE:
            raise ValueError('pressure reserve cannot weaken the two GiB floor')
        super().__init__(output,ceiling,enabled=enabled)
        self.experimental_commit=experimental
        self.commit_requests=local()
        self.all_commit_peaks={}
        self.conservative_groups=set()
        self.pressure_stops={}
        self.resource_stop_history=[]
        self.reported_stops=set()
        self.process_groups={}
        self.pressure_reserve_bytes=pressure_reserve_bytes
        self.ready_standby=set()

    def __exit__(self,*failure):
        try:
            return super().__exit__(*failure)
        finally:
            WriteJson(self.output/'CommitExperiment.json',{'enabled':self.experimental_commit,
                'learned_commit_multiplier':1.10 if self.experimental_commit else 1.25,
                'rss_multiplier':1.25,'successful_samples_required':REPRESENTATIVE_WORK_SAMPLES,
                'experimental_bootstrap_commit_floor':self.experimental_commit,
                'pressure_reserve_bytes':self.pressure_reserve_bytes,
                'conservative_retry_groups':sorted(self.conservative_groups),
                'all_observed_commit_peaks':[{'operation':key[0],'max_files':key[1],'bytes':value}
                    for key,value in sorted(self.all_commit_peaks.items())],
                'resource_stops':self.resource_stop_history,
                'containment':'held native process private commit only; escaped descendants and unrelated applications are not capped'})

    def estimate(self,workload):
        rss,commit,cpu=super().estimate(workload)
        profile=self.profiles[workload]
        if not self.experimental_commit:
            return rss,commit,cpu
        peak=max(self.all_commit_peaks.get(workload,0),
            max((state.peak_commit for state in self.processes.values() if state.workload==workload),default=0),
            max((row[1] for row in profile.completed),default=0))
        self.all_commit_peaks[workload]=peak
        request=getattr(self.commit_requests,'request',None)
        reduced=request is not None and request[0] not in self.conservative_groups
        floor=startup_estimates(workload)[1]
        if reduced and len(profile.completed)>=REPRESENTATIVE_WORK_SAMPLES:
            commit=max(floor,math.ceil(peak*1.10))
        else:
            commit=max(commit,floor,math.ceil(peak*1.25))
        return rss,commit,cpu

    def native_commit_limit(self):
        request=getattr(self.commit_requests,'request',None)
        if not self.experimental_commit or request is None or request[0] in self.conservative_groups:
            return None
        profile=self.profiles.get(request[1])
        if profile is None or len(profile.completed)<REPRESENTATIVE_WORK_SAMPLES:
            return None
        return self.estimate(request[1])[1]

    def standby_count(self):
        return sum(state.kind == 'standby' for state in self.processes.values())

    def standby_credit_pid(self):
        return next((pid for pid in self.processes if pid in self.ready_standby),None)

    def standby_remaining(self,pid):
        rss,commit,_=self.estimate(('standby',0))
        row=next((row for row in self.latest['owned_processes'] if row['pid']==pid),{}) if self.latest else {}
        return max(0,rss-(row.get('working_set_bytes') or 0)),max(0,commit-(row.get('commit_bytes') or 0))

    def pending_work(self):
        pending_cpu,live_cpu,reserved_rss,reserved_commit=self.pending_phases()
        standby=[pid for pid,state in self.processes.items() if state.kind=='standby']
        if not standby:
            return pending_cpu,live_cpu,reserved_rss,reserved_commit
        _,_,cores=self.estimate(('standby',0))
        for pid in standby:
            rss,commit=self.standby_remaining(pid)
            reserved_rss+=rss
            reserved_commit+=commit
            if pid in self.starting_pids:
                pending_cpu+=cores
        return pending_cpu,live_cpu,reserved_rss,reserved_commit

    def limit(self,memory=None,*,workload=('measure',1)):
        extra=self.pressure_reserve_bytes-MEMORY_RESERVE
        credit=self.standby_credit_pid() if workload[0] in ('author','reopen') else None
        if credit is not None or (extra and (workload[0]=='standby' or self.standby_count())):
            memory=dict(self.latest if memory is None else memory)
            rss,commit=self.standby_remaining(credit) if credit is not None else (0,0)
            memory['available_physical_bytes']+=rss-extra
            memory['available_commit_bytes']+=commit-extra
        return super().limit(memory,workload=workload)

    def pending_phases(self):
        if not self.experimental_commit:
            return super().pending_work()
        observed={row['pid']:row for row in self.latest['owned_processes'] if row['pid'] in self.processes} if self.latest else {}
        pending_cpu=live_cpu=reserved_rss=reserved_commit=0
        for workload,pid in self.lanes.values():
            rss,commit,cores=super().estimate(workload)
            commit=max(commit,startup_estimates(workload)[1],math.ceil(self.all_commit_peaks.get(workload,0)*1.25))
            state=self.processes.get(pid)
            if state is not None and state.process.commit_limit_bytes is not None:
                commit=state.process.commit_limit_bytes
            row=observed.get(pid)
            if row is None:
                pending_cpu+=cores
                reserved_rss+=rss
                reserved_commit+=commit
            else:
                live_cpu+=cores
                reserved_rss+=max(0,rss-(row['working_set_bytes'] or 0))
                reserved_commit+=max(0,commit-(row['commit_bytes'] or 0))
        return pending_cpu,live_cpu,reserved_rss,reserved_commit

    @contextmanager
    def admit_phase(self,manifest,phase,launch,*,file_count):
        self.commit_requests.request=(str(manifest),workload_key('author' if phase=='first' else 'reopen',file_count))
        try:
            with super().admit_phase(manifest,phase,launch,file_count=file_count) as result:
                with self.condition:
                    self.process_groups[result[1].pid]=str(manifest)
                    self.phase_event('commit_policy',str(manifest),pid=result[1].pid,
                        process_commit_limit_bytes=result[1].commit_limit_bytes,
                        conservative_retry=str(manifest) in self.conservative_groups)
                yield result
        finally:
            self.commit_requests.request=None

    def sample(self):
        super().sample()
        if not self.experimental_commit:
            return
        with self.condition:
            low={key:self.latest[key] for key in ('available_physical_bytes','available_commit_bytes')
                if self.latest[key]<self.pressure_reserve_bytes}
            active={pid:state for pid,state in self.processes.items() if state.kind=='work' and state.process.poll() is None}
            pending=any(pid in active for pid in self.pressure_stops)
            if low and active and not pending and not self.standby_count():
                starting=[pid for pid in active if pid in self.starting_pids]
                pid=starting[-1] if starting else next(reversed(active))
                self.pressure_stops[pid]={'reason':'host_pressure','reserve_bytes':self.pressure_reserve_bytes,**low}
                self.phase_event('pressure_abort',self.process_groups.get(pid,''),pid=pid,**self.pressure_stops[pid])
                self.condition.notify_all()

    def resource_failure(self,process,*,failed=False):
        if not self.experimental_commit:
            return None
        with self.condition:
            reason=self.pressure_stops.get(process.pid)
            if reason is None and process.memory_limit_hit():
                reason={'reason':'process_commit_limit','limit_bytes':process.commit_limit_bytes,
                    'events':list(process.memory_limit_events)}
                self.pressure_stops[process.pid]=reason
            if reason is None and failed and process.commit_limit_bytes is not None:
                group=self.process_groups[process.pid]
                self.conservative_groups.add(group)
                self.phase_event('conservative_after_unknown_failure',group,pid=process.pid,
                    process_commit_limit_bytes=process.commit_limit_bytes,
                    memory_notification_observed=False,original_classification_preserved=True)
            if reason is not None:
                group=self.process_groups[process.pid]
                if process not in self.reported_stops:
                    from ApplicationWorkers.WindowsIdentity import creation_time
                    self.resource_stop_history.append({'group':group,'pid':process.pid,
                        'created':creation_time(process.handle),**reason})
                    self.reported_stops.add(process)
                self.conservative_groups.add(group)
                return dict(reason,conservative_retry=True)
        return None

    def untrack(self,process,*,representative=True):
        with self.condition:
            state=self.processes.get(process.pid)
            if self.experimental_commit and state is not None and state.workload is not None:
                values=process_counters(process)
                peak=max(state.peak_commit,values[4] if values is not None and values[4] is not None else 0)
                self.all_commit_peaks[state.workload]=max(self.all_commit_peaks.get(state.workload,0),peak)
            try:
                return super().untrack(process,representative=representative)
            finally:
                self.ready_standby.discard(process.pid)
                self.pressure_stops.pop(process.pid,None)
                self.process_groups.pop(process.pid,None)
                self.reported_stops.discard(process)
