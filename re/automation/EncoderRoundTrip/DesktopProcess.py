from ctypes import POINTER, Structure, WinError, byref, c_int, c_size_t, c_void_p, get_last_error, sizeof, wintypes
import os
import secrets
import subprocess

import pywintypes
import win32api
import win32event
import win32file
import win32job
import win32process

from WindowsApi import KERNEL, create_suspended


KERNEL.GetQueuedCompletionStatus.argtypes = [wintypes.HANDLE, POINTER(wintypes.DWORD),
    POINTER(c_size_t), POINTER(c_void_p), wintypes.DWORD]
KERNEL.GetQueuedCompletionStatus.restype = wintypes.BOOL
KERNEL.SetInformationJobObject.argtypes = [wintypes.HANDLE,c_int,c_void_p,wintypes.DWORD]
KERNEL.SetInformationJobObject.restype = wintypes.BOOL


class MemoryCompletion(Structure):
    _fields_=[('key',c_void_p),('port',wintypes.HANDLE)]


class DesktopProcess:
    def __init__(self, argv, cwd, *, stdout=None, stderr=None, hold_stdin=False, allow_descendants=False, environment=None, commit_limit_bytes=None):
        self.job = win32job.CreateJobObject(None, f"Local\\KitDesktop-{secrets.token_hex(24)}")
        if win32api.GetLastError() == 183:
            self.job.Close()
            raise OSError("desktop job object already exists")
        self.handle = None
        self.returncode = None
        self.stdin = None
        self.memory_port = None
        self.memory_limit_events = []
        self.commit_limit_bytes = commit_limit_bytes
        source = None
        try:
            limits = win32job.QueryInformationJobObject(self.job, win32job.JobObjectExtendedLimitInformation)
            limits["BasicLimitInformation"]["LimitFlags"] = win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if allow_descendants:
                limits["BasicLimitInformation"]["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK
            if commit_limit_bytes is not None:
                if type(commit_limit_bytes) is not int or commit_limit_bytes < 1:
                    raise ValueError("owned process commit limit must be positive bytes")
                limits["BasicLimitInformation"]["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_PROCESS_MEMORY
                limits["ProcessMemoryLimit"] = commit_limit_bytes
                self.memory_port = win32file.CreateIoCompletionPort(win32file.INVALID_HANDLE_VALUE, None, 0, 1)
                completion=MemoryCompletion(1,int(self.memory_port))
                if not KERNEL.SetInformationJobObject(int(self.job),win32job.JobObjectAssociateCompletionPortInformation,
                    byref(completion),sizeof(completion)):
                    raise WinError(get_last_error())
            win32job.SetInformationJobObject(self.job, win32job.JobObjectExtendedLimitInformation, limits)
            if commit_limit_bytes is not None:
                applied=win32job.QueryInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation)
                self.commit_limit_bytes=int(applied['ProcessMemoryLimit'])
                if not 0<self.commit_limit_bytes<=commit_limit_bytes:
                    raise ValueError('owned process commit limit readback differs from admission')
            if hold_stdin:
                source, writer = os.pipe()
                try:
                    self.stdin = os.fdopen(writer, "wb")
                except BaseException:
                    os.close(writer)
                    raise
            with open(os.devnull, "wb") as sink:
                output = (stdout if stdout is not None else sink).fileno()
                error_output = stderr.fileno() if stderr is not None else output
                info = create_suspended(
                    argv, cwd, os.environ if environment is None else environment, output, error_output, int(self.job), stdin=source, hidden=True
                )
                self.handle = info.process
                self.pid = int(info.pid)
                try:
                    if win32process.ResumeThread(info.thread) != 1:
                        raise OSError("desktop process did not resume from initial suspension")
                finally:
                    KERNEL.CloseHandle(info.thread)
        except BaseException:
            self.close()
            raise
        finally:
            if source is not None:
                os.close(source)

    def poll(self):
        if self.returncode is None and win32event.WaitForSingleObject(self.handle, 0) == win32event.WAIT_OBJECT_0:
            self.returncode = win32process.GetExitCodeProcess(self.handle)
        return self.returncode

    def wait(self, timeout):
        if win32event.WaitForSingleObject(self.handle, int(timeout * 1000)) != win32event.WAIT_OBJECT_0:
            raise subprocess.TimeoutExpired("owned desktop process", timeout)
        return self.poll()

    def kill(self):
        try:
            win32process.TerminateProcess(self.handle, 1)
        except pywintypes.error:
            if self.poll() is None:
                raise
            return False
        return True

    def memory_limit_hit(self):
        if self.memory_port is not None:
            while True:
                message, key, pid = wintypes.DWORD(), c_size_t(), c_void_p()
                ok=KERNEL.GetQueuedCompletionStatus(int(self.memory_port),byref(message),byref(key),byref(pid),0)
                error=get_last_error() if not ok else 0
                if error == 258:
                    break
                if error:
                    raise OSError(error, "owned memory notification failed")
                if message.value in (win32job.JOB_OBJECT_MSG_PROCESS_MEMORY_LIMIT, win32job.JOB_OBJECT_MSG_JOB_MEMORY_LIMIT):
                    if pid.value != self.pid:
                        raise ValueError('memory limit notification differs from owned process')
                    self.memory_limit_events.append({"message": message.value, "pid": pid.value, "key": key.value})
        return bool(self.memory_limit_events)

    def close(self):
        try:
            self.job.Close()
        finally:
            try:
                if self.handle is not None:
                    KERNEL.CloseHandle(self.handle)
                    self.handle = None
            finally:
                if self.stdin is not None:
                    self.stdin.close()
                if self.memory_port is not None:
                    self.memory_port.Close()
