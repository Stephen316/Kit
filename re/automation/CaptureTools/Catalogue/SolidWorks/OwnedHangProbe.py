# SPDX-License-Identifier: MIT
import json
import sys
from functools import partial
from pathlib import Path
from secrets import token_hex
from sys import _base_executable as binary
from threading import Lock, Thread
from time import monotonic, sleep, time

sys.path[:0] = [str(Path(__file__).resolve().parents[3])]

from CaptureTools.Catalogue.SolidWorks.CatalogueCommitCapacity import CatalogueCommitCapacity
from CaptureTools.Catalogue.SolidWorks.DesktopCatalogue import CatalogueDesktop, HungSeconds, RetainedCount
from CaptureTools.Catalogue.SolidWorks.DesktopRecovery import BLOCKED_RETRIES, DesktopGroup, DesktopGroupFailure, DesktopPhaseFailure
from CaptureTools.Catalogue.SolidWorks.DesktopRetryKind import DesktopRetryKind
from CaptureTools.Catalogue.SolidWorks.DesktopStandby import DesktopStandby
from CaptureTools.Catalogue.SolidWorks.OwnedHang import HungWindows
from EncoderRoundTrip.DesktopProcess import DesktopProcess
from EncoderRoundTrip.DesktopSession import stop_owned

WINDOW = """
import ctypes,sys,time
from ctypes import wintypes as w
u=ctypes.WinDLL('user32')
u.CreateWindowExW.restype=w.HWND
u.CreateWindowExW.argtypes=[w.DWORD,w.LPCWSTR,w.LPCWSTR,w.DWORD,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,w.HWND,w.HMENU,w.HINSTANCE,w.LPVOID]
u.CreateWindowExW(0,'STATIC','KitHangProbe',0,0,0,10,10,None,None,None,None)
message=w.MSG()
end=time.monotonic()+float(sys.argv[1])
while time.monotonic()<end:
    while u.PeekMessageW(ctypes.byref(message),None,0,0,1):
        u.DispatchMessageW(ctypes.byref(message))
    time.sleep(.05)
time.sleep(600)
"""
SOLID_OWNER = Path(__file__).with_name("SolidOwner.cs")
STANDBY_REGISTRATION = """
import os, site, sys, time
site.addsitedir(sys.argv[1])
import pythoncom
moniker = pythoncom.CreateItemMoniker(None, f'SolidWorks_PID_{os.getpid()}')
table = pythoncom.GetRunningObjectTable()
cookie = table.Register(1, moniker, moniker)
try:
    time.sleep(120)
finally:
    table.Revoke(cookie)
"""


def alive(pid):
    import win32api, win32con, win32process
    try:
        handle = win32api.OpenProcess(win32con.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    except Exception:
        return False
    try:
        return win32process.GetExitCodeProcess(handle) == 259
    finally:
        handle.Close()


def session(root, capacity, modes):
    desktop = CatalogueDesktop.__new__(CatalogueDesktop)
    desktop.root = root
    desktop.host = {"interop_assembly": str(root/"Interop.dll"), "phase_seconds": 240}
    desktop.capacity = capacity
    desktop.exe = Path(binary)
    desktop.standby = DesktopStandby(desktop, 0)
    desktop.next_launch = 0.0
    desktop.campaign = "probe"
    desktop.hung_seconds = 45
    desktop.hang_lock = Lock()
    desktop.hung = {}
    desktop.hang_spans = []
    desktop.held_for = ()
    desktop.worker_script = Path(__file__).with_name("OwnedHangWorker.ps1")
    desktop.modes = list(modes)
    desktop.launched = []
    desktop.modes_by_pid = {}
    real = CatalogueDesktop.launch

    def launch():
        mode = desktop.modes[0]
        desktop.native_command = [binary, "-c", WINDOW, "2" if mode in {"hang", "slow"} else "600"]
        started, delay = real(desktop)
        if started is None:
            return started, delay
        desktop.modes.pop(0)
        pid = started[1].pid
        desktop.launched.append(pid)
        desktop.modes_by_pid[pid] = mode
        if mode == "slow":
            (root/("Slow-"+str(pid))).touch()
        if mode == "healthy":
            (root/("Healthy-"+str(pid))).write_text("")
        if mode == "unregistered":
            (root/("Unregistered-"+str(pid))).write_text("")
        return started, delay

    desktop.launch = launch
    return desktop


def group(root, index=0, recipe="P02"):
    case = root/("Case"+"AB"[index])
    case.mkdir()
    configuration = case/"ConfiguredCase.json"
    configuration.write_text(json.dumps({"recipe": recipe, "parameters": {}, "options": {}}))
    manifest = root/("DesktopGroup"+str(index)+".json")
    rows = [{"output": str(case), "configuration": str(configuration)}]
    manifest.write_text(json.dumps({"schema": 1, "cases": rows}))
    return manifest, rows


def detection(root):
    window = DesktopProcess([binary, "-c", WINDOW, "3"], root)
    try:
        sleep(1)
        assert HungWindows(window.pid) == []
        deadline = monotonic()+20
        while not (found := HungWindows(window.pid)) and monotonic() < deadline:
            sleep(.5)
        assert any(row["title"] == "KitHangProbe" for row in found), found
        assert HungWindows(4) == []
    finally:
        window.kill()
        window.wait(timeout=10)
        window.close()


def handoff(root):
    # Independent GUI threads allow the first HWND to recover while the second remains hung.
    code = "import threading\n" + WINDOW.split("u.CreateWindowExW(0")[0] + """
def window(title):
    u.CreateWindowExW(0,'STATIC',title,0,0,0,10,10,None,None,None,None)
    open(title+'.ready','w').close()
    message=w.MSG()
    while not __import__('os').path.exists(title):
        time.sleep(.05)
    while True:
        while u.PeekMessageW(ctypes.byref(message),None,0,0,1):
            u.DispatchMessageW(ctypes.byref(message))
        time.sleep(.05)
threading.Thread(target=window,args=('first',),daemon=True).start()
while not __import__('os').path.exists('next'):
    time.sleep(.05)
window('second')
"""
    window = DesktopProcess([binary, "-c", code], root)
    try:
        desktop = session(root, None, [])
        def wait_for(titles):
            deadline = monotonic()+30
            while monotonic()<deadline:
                hang = desktop.observe_hang(window, 1)
                if hang and {item['title'] for item in hang['windows'] if item['title'] in {'first','second'}} == titles:
                    return hang
                sleep(.1)
            raise AssertionError(titles)
        deadline = monotonic()+15
        while not (root/'first.ready').exists():
            assert window.poll() is None and monotonic()<deadline
            sleep(.05)
        wait_for({'first'})
        sleep(31)
        registration = time()
        (root/'next').touch()
        wait_for({'first','second'})
        (root/'first').touch()
        hang = wait_for({'second'})
        assert hang['seconds'] < 10, hang
        assert desktop.sibling_hangs(0, registration, time()) == []
        assert desktop.sibling_hangs(0, registration-40, registration)
    finally:
        window.kill()
        window.wait(timeout=10)
        window.close()


def long_build(root):
    with CatalogueCommitCapacity(root, 1, experimental=False) as capacity:
        desktop = session(root, capacity, ["slow"])
        desktop.hung_seconds = HungSeconds(desktop.host)
        observe = desktop.observe_hang
        observations = []

        def observe_long_build(cad, created):
            hang = observe(cad, created)
            if hang is not None:
                if not observations:
                    with desktop.hang_lock:
                        for span in desktop.hung[cad.pid].values():
                            span["first"] -= 14 * 60
                elif hang["seconds"] >= 14 * 60:
                    (root/("Healthy-"+str(cad.pid))).touch()
                observations.append(hang)
            return hang

        desktop.observe_hang = observe_long_build
        manifest, rows = group(root)
        desktop.phase(manifest, "first", RetainedCount(rows, "first"))
        life = json.loads(next(root.glob("first-*/Lifetime.json")).read_text())
        assert observations[-1]["seconds"] >= 840 and observations[-1]["threshold_seconds"] == 1200
        assert life["pid"] == observations[-1]["pid"] and life["exit_observed"] and "failure" not in life
        (root/"ObservedHang.json").write_text(json.dumps(observations[-1]))


def watchdog(root, foreign):
    with CatalogueCommitCapacity(root, 4, experimental=False) as capacity:
        desktop = session(root, capacity, ["hang", "unregistered", "healthy", "healthy"])
        hung_group = DesktopGroup(desktop, group(root, 0, "P02"), RetainedCount)
        blocked_group = DesktopGroup(desktop, group(root, 1, "P03"), RetainedCount)
        outcome = {}
        first = Thread(target=lambda: outcome.update(hung=hung_group.run("first")))
        second = Thread(target=lambda: outcome.update(blocked=blocked_group.run("first")))
        first.start()
        deadline = monotonic()+30
        while not desktop.launched and monotonic() < deadline:
            sleep(.05)
        second.start()
        deadline = monotonic()+60
        while not desktop.hung and monotonic() < deadline:
            sleep(.2)
        assert desktop.hung and len(desktop.launched) == 2, (desktop.hung, desktop.launched)
        hung_pid, blocked_pid = desktop.launched
        assert desktop.modes_by_pid == {hung_pid: "hang", blocked_pid: "unregistered"}
        first.join(timeout=240)
        second.join(timeout=240)
        assert not first.is_alive() and not second.is_alive() and {"hung", "blocked"} <= outcome.keys(), outcome
    lives = {life["pid"]: life for life in (json.loads(path.read_text()) for path in root.glob("first-*/Lifetime.json"))}
    life = lives[hung_pid]
    assert life["retry_kind"] == "owned_ui_hung" and life["owned_hung"]["pid"] == hung_pid and life["owned_hung"]["created"] == life["created"]
    assert life["owned_hung"]["seconds"] >= 45 and life["owned_hung"]["threshold_seconds"] == 45
    assert any(row["title"] == "KitHangProbe" for row in life["owned_hung"]["windows"])
    assert life["forced_stop"] is True and life["exit_observed"] is True and life["timed_out"] is False
    victim = lives[blocked_pid]
    assert "attached" not in victim and victim["retry_kind"] == "blocked_by_hung_owned", victim
    assert [row["pid"] for row in victim["blocked_by_hung_owned"]] == [hung_pid]
    assert victim["native_retry_backoff"] == {"reason": "blocked_by_hung_owned", "operation": "author", "delay_seconds": 0,
        "held_by": "hung_owned_launch_hold"}
    assert victim["forced_stop"] is True and victim["exit_observed"] is True
    assert capacity.registration_timeouts == 0 and capacity.author_failures == 1
    assert hung_group.attempts["first"] == 2 and hung_group.blocked["first"] == []
    assert blocked_group.attempts["first"] == 1 and len(blocked_group.blocked["first"]) == 1
    assert blocked_group.failures == [] and blocked_group.blocked["first"][0]["blockers"][0]["pid"] == hung_pid
    retried = [pid for pid in desktop.launched[2:]]
    assert len(retried) == 2 and all(desktop.modes_by_pid[pid] == "healthy" for pid in retried)
    assert not any(alive(pid) for pid in desktop.launched) and alive(foreign.pid)
    assert desktop.hung == {}
    events = [json.loads(line) for line in (root/"PhaseScheduling.jsonl").read_text().splitlines()]
    names = [event["event"] for event in events]
    hold = names.index("hung_owned_launch_hold")
    stop = names.index("owned_hung_stop")
    release = names.index("hung_owned_launch_release")
    retry_admissions = [index for index, event in enumerate(events) if event["event"] == "admitted" and event["pid"] in retried]
    assert hold < stop < release < min(retry_admissions), names
    assert events[hold]["pids"] == [hung_pid] and events[release]["pids"] == []
    for index in (0, 1):
        assert json.loads((root/("DesktopGroup"+str(index)+".Recovery.json")).read_text())["status"] == "first-completed"


def blocked(root):
    sessions = []

    class Session:
        def __init__(self):
            self.root = root

        def phase(self, manifest, phase, count):
            folder = root/("first-"+token_hex(4))
            folder.mkdir()
            from subprocess import run
            process = run([sys.executable, "-B", __file__, "--blocked-worker", str(folder)], check=False)
            assert process.returncode == 1
            life = json.loads((folder/"Lifetime.json").read_text())
            sessions.append(life["retry_kind"])
            raise DesktopPhaseFailure(folder, life)

    recovery = DesktopGroup(Session(), group(root), RetainedCount)
    try:
        recovery.run("first")
    except DesktopGroupFailure:
        pass
    else:
        raise AssertionError("counted registration timeouts must exhaust the group")
    assert sessions == ["blocked_by_hung_owned"]*(BLOCKED_RETRIES+3), sessions
    receipt = json.loads((root/"DesktopGroup0.Recovery.json").read_text())
    assert receipt["status"] == "exhausted" and receipt["attempts"]["first"] == 3
    assert [row["attempt"] for row in receipt["failures"]] == [1, 2, 3]
    assert len(receipt["blocked_by_hung_owned"]["first"]) == BLOCKED_RETRIES


def classification(root):
    source = SOLID_OWNER.read_text(encoding="utf-8")
    assert '"Owned SOLIDWORKS automation unavailable owned_rot="+missingOwned+' in source
    assert '" rejected_calls="+rejected+" process_exited="+process.HasExited' in source
    wrapped = ("RunRetainedSolid.ps1 : Exception calling \"AttachOwned\" with \"4\" argument(s): \"Owned SOLIDWORKS automation unavailable \n"
        "owned_rot=575 rejected_calls=0 process_exited=False\"")
    base = {"exit_observed": True, "attached": None, "worker_exit_code": 1}
    assert DesktopRetryKind(base, wrapped) == "owned_registration_timeout"
    assert DesktopRetryKind(base, wrapped.replace("unavailable \n", "unavailable global_rot=0 ")) == "owned_registration_timeout"
    assert DesktopRetryKind({**base, "blocked_by_hung_owned": [{"pid": 2}]}, wrapped) == "blocked_by_hung_owned"
    assert DesktopRetryKind({**base, "attached": time(), "owned_hung": {"seconds": 120}}, "0x800706BA") == "owned_ui_hung"
    assert DesktopRetryKind({**base, "exit_observed": False}, wrapped) is None
    assert HungSeconds({}) == 1200 and HungSeconds({"owned_hung_seconds": 300}) == 300
    for value in (10, 2000, 120.0, True):
        try:
            HungSeconds({"owned_hung_seconds": value})
        except ValueError:
            continue
        raise AssertionError(value)


def standby_replacement(root):
    def wait_ready(previous=None):
        deadline = monotonic() + 15
        with capacity.condition:
            while True:
                entry = next((entry for entry in desktop.standby.available
                              if entry.ready is not None and entry.process.pid != previous), None)
                if entry is not None:
                    return entry.process
                assert monotonic() < deadline, "disposable startup did not register"
                capacity.condition.wait(timeout=.25)

    with CatalogueCommitCapacity(root, 1, enabled=False) as capacity:
        desktop = session(root, capacity, [])
        desktop.standby = DesktopStandby(desktop, 1)
        desktop.native_command = [binary, "-c", STANDBY_REGISTRATION,
                                  str(Path(sys.prefix) / "Lib/site-packages")]
        with desktop.standby:
            victim = wait_ready()
            with capacity.condition:
                victim.kill()
                victim.wait(timeout=10)
            expected = wait_ready(victim.pid)
            assignment = {}
            launch = partial(CatalogueDesktop.launch, desktop, assignment)
            with capacity.admit_phase(root / "group.json", "first", launch, file_count=1) as (_, owned):
                try:
                    assert owned is expected and owned is not victim and assignment["prestarted"] is True
                    assert capacity.standby_credit_pid() is None
                finally:
                    stop_owned(owned, root, {}, capacity)
    events = [json.loads(line) for line in (root / "PhaseScheduling.jsonl").read_text().splitlines()]
    discarded = next(event for event in events if event["event"] == "standby_discarded" and event["pid"] == victim.pid)
    assert discarded["standby_discard_reason"] == "idle_exit" and discarded["exit_observed"] is True
    assert [event["pid"] for event in events if event["event"] == "admitted"] == [expected.pid]


def main():
    if sys.argv[1] == "--blocked-worker":
        import os
        life = {"phase":"first","operation":"author","exit_observed":True,"attached":None,"worker_exit_code":1,
            "pid":os.getpid(),"blocked_by_hung_owned":[{"pid":os.getppid(),"overlap_seconds":40}]}
        life["retry_kind"] = DesktopRetryKind(life, "Owned SOLIDWORKS automation unavailable owned_rot=575 rejected_calls=0 process_exited=False")
        (Path(sys.argv[2])/"Lifetime.json").write_text(json.dumps(life))
        sys.exit(1)
    base = Path(sys.argv[1])
    base.mkdir(parents=True)
    foreign = DesktopProcess([binary, "-c", "import time; time.sleep(300)"], base)
    try:
        scenarios = (("HungWindowDetection", detection), ("SiblingHangRealPhases", lambda root: watchdog(root, foreign)),
            ("BlockedRetryBound", blocked), ("RetryClassification", classification), ("LongP02Build", long_build),
            ("WindowHandoffAndBriefOverlap", handoff), ("StandbyReplacement", standby_replacement))
        for name, check in scenarios:
            root = base/name
            root.mkdir()
            check(root.resolve())
        assert foreign.poll() is None
    finally:
        foreign.kill()
        foreign.wait(timeout=10)
        foreign.close()
    print("passed owned hang scenarios: " + ", ".join(name for name, _ in scenarios))


if __name__ == "__main__":
    main()
