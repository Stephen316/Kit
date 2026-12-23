import os
import secrets
import signal
import subprocess
import time

import pywintypes
import win32api
import win32con
import win32event
import win32job
import win32process

from ApplicationWorkers.WindowsIdentity import creation_time, process_start
from WindowsApi import KERNEL, create_suspended
from WindowsJobMembers import has_job_members, observed_members


JOBS = {}


class WindowsProcess:
    def __init__(self, argv, root, environment, stdout, stderr, *, stdin=None, suspended=False, survives=False):
        self.survives = survives
        self.handle = None
        self.thread = None
        self.job = None
        self.pid = None
        self.returncode = None
        self.peak_memory_bytes = 0
        # job membership drops before a killed process has released its handles and signalled exit
        self.exiting = {}
        self.job_name = f"Local\\KitResearch-{secrets.token_hex(24)}"
        info = None
        try:
            self.job = win32job.CreateJobObject(None, self.job_name)
            if win32api.GetLastError() == 183:
                self.job.Close()
                self.job = None
                raise OSError("session job object already exists")
            limits = win32job.QueryInformationJobObject(self.job, win32job.JobObjectExtendedLimitInformation)
            limits["BasicLimitInformation"]["LimitFlags"] = win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            win32job.SetInformationJobObject(self.job, win32job.JobObjectExtendedLimitInformation, limits)
            info = create_suspended(argv, root, environment, stdout, stderr, int(self.job), stdin=stdin)
            self.handle = info.process
            self.thread = info.thread
            self.pid = int(info.pid)
            self.identity = creation_time(self.handle)
            if not win32job.IsProcessInJob(self.handle, self.job):
                raise OSError("runner was not created inside its session job")
            JOBS[self.pid] = self
            if not suspended:
                self.resume()
        except BaseException as error:
            try:
                if self.handle is not None and win32event.WaitForSingleObject(self.handle, 0) == win32event.WAIT_TIMEOUT:
                    win32process.TerminateProcess(self.handle, 1)
                if self.job is not None:
                    win32job.TerminateJobObject(self.job, 1)
                if self.handle is not None:
                    win32event.WaitForSingleObject(self.handle, 5000)
            finally:
                self.close()
            if isinstance(error, pywintypes.error):
                raise OSError(f"Windows runner setup failed: {error.winerror}") from error
            raise

    def resume(self):
        if self.thread is None:
            raise OSError("runner has no held initial thread")
        try:
            if self.survives:
                # its own handle keeps the job open when the starter dies, and closes it when this process exits
                # detached, because the returned number names a handle in that process and must not be closed in this one
                win32api.DuplicateHandle(win32api.GetCurrentProcess(), int(self.job), self.handle, 0, False, win32con.DUPLICATE_SAME_ACCESS).Detach()
            if win32process.ResumeThread(self.thread) != 1:
                raise OSError("runner thread did not resume from its initial suspension")
        except pywintypes.error as error:
            raise OSError(f"Windows runner resume failed: {error.winerror}") from error
        finally:
            KERNEL.CloseHandle(self.thread)
            self.thread = None

    def poll(self):
        if self.returncode is None and win32event.WaitForSingleObject(self.handle, 0) == win32event.WAIT_OBJECT_0:
            self.returncode = win32process.GetExitCodeProcess(self.handle)
            try:
                self.peak_memory_bytes = win32process.GetProcessMemoryInfo(self.handle)["PeakWorkingSetSize"]
            except pywintypes.error as error:
                if self.peak_memory_bytes == 0:
                    raise OSError("runner peak memory measurement unavailable") from error
        return self.returncode

    def wait(self, timeout=None):
        duration = win32event.INFINITE if timeout is None else max(0, int(timeout * 1000))
        if win32event.WaitForSingleObject(self.handle, duration) == win32event.WAIT_TIMEOUT:
            raise subprocess.TimeoutExpired("research runner", timeout)
        return self.poll()

    def hold_members(self):
        members = observed_members(self.job)
        for pid in members or ():
            if pid in self.exiting:
                continue
            try:
                handle = win32api.OpenProcess(win32con.PROCESS_QUERY_LIMITED_INFORMATION | win32con.SYNCHRONIZE, False, pid)
            except pywintypes.error as error:
                if error.winerror == 87:
                    continue
                raise OSError(f"Windows job member hold failed: {error.winerror}") from error
            if win32job.IsProcessInJob(handle, self.job):
                self.exiting[pid] = handle
            else:
                handle.Close()

    def release_members(self):
        while self.exiting:
            self.exiting.popitem()[1].Close()

    def finish(self):
        if self.poll() is None:
            return None
        until = time.monotonic() + 5
        while True:
            self.hold_members()
            win32job.TerminateJobObject(self.job, 1)
            if not has_job_members(self.job):
                break
            if time.monotonic() >= until:
                raise OSError("Windows job descendants did not terminate")
            time.sleep(0.01)
        for handle in self.exiting.values():
            remaining = max(0, int((until - time.monotonic()) * 1000))
            if win32event.WaitForSingleObject(handle, remaining) != win32event.WAIT_OBJECT_0:
                raise OSError("Windows job descendants did not exit")
        self.release_members()
        return {"exit_status": self.returncode, "signal": None, "peak_memory_bytes": self.peak_memory_bytes}

    def signal(self, number):
        if number not in (signal.SIGTERM, 9):
            raise ValueError("Windows session stops accept only graceful or hard termination")
        if number == signal.SIGTERM:
            try:
                os.kill(self.pid, signal.CTRL_BREAK_EVENT)
                return True
            except OSError:
                return False
        self.hold_members()
        win32job.TerminateJobObject(self.job, 1)
        if self.thread is not None:
            KERNEL.CloseHandle(self.thread)
            self.thread = None
        return True

    def memory(self):
        members = observed_members(self.job)
        if members is None:
            raise OSError("session memory measurement requires a complete job membership snapshot")
        total = 0
        for pid in members:
            try:
                handle = win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION | win32con.PROCESS_VM_READ | win32con.SYNCHRONIZE, False, pid)
            except pywintypes.error as error:
                if error.winerror == 87:
                    continue
                raise OSError(f"session memory measurement failed: {error.winerror}") from error
            try:
                counters = win32process.GetProcessMemoryInfo(handle)
                total += counters["WorkingSetSize"]
                if pid == self.pid:
                    self.peak_memory_bytes = max(self.peak_memory_bytes, counters["PeakWorkingSetSize"])
            except pywintypes.error as error:
                if win32event.WaitForSingleObject(handle, 0) != win32event.WAIT_OBJECT_0:
                    raise OSError(f"session memory measurement failed: {error.winerror}") from error
            finally:
                handle.Close()
        return total

    def close(self):
        JOBS.pop(self.pid, None)
        self.release_members()
        if self.thread is not None:
            KERNEL.CloseHandle(self.thread)
            self.thread = None
        if self.job is not None:
            self.job.Close()
            self.job = None
        if self.handle is not None:
            KERNEL.CloseHandle(self.handle)
            self.handle = None


def stop_orphan(pid, recorded, grace, job_name):
    if process_start(pid) != recorded:
        return False
    if not isinstance(job_name, str) or not job_name.startswith("Local\\KitResearch-"):
        raise OSError("session has no recorded Windows job identity")
    try:
        process = win32api.OpenProcess(win32con.PROCESS_QUERY_LIMITED_INFORMATION | win32con.SYNCHRONIZE, False, pid)
    except pywintypes.error as error:
        if error.winerror == 87 and process_start(pid) != recorded:
            return False
        raise OSError(f"Windows orphan identity open failed: {error.winerror}") from error
    try:
        try:
            job = win32job.OpenJobObject(win32job.JOB_OBJECT_TERMINATE | win32job.JOB_OBJECT_QUERY, False, job_name)
        except pywintypes.error as error:
            if error.winerror == 2:
                if win32event.WaitForSingleObject(process, max(5000, int(grace * 1000))) == win32event.WAIT_OBJECT_0:
                    return True
                raise OSError("Windows orphan job disappeared while its process remained live") from error
            raise OSError(f"Windows orphan job open failed: {error.winerror}") from error
        try:
            if creation_time(int(process)) != recorded or not win32job.IsProcessInJob(process, job):
                return False
            win32job.TerminateJobObject(job, 1)
            until = time.monotonic() + max(grace, 5)
            while time.monotonic() < until:
                if not has_job_members(job):
                    remaining = max(0, int((until - time.monotonic()) * 1000))
                    return win32event.WaitForSingleObject(process, remaining) == win32event.WAIT_OBJECT_0
                time.sleep(0.05)
            return False
        finally:
            job.Close()
    finally:
        process.Close()
