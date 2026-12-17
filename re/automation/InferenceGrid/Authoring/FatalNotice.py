# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from ctypes import byref, c_ulonglong
from hashlib import sha256
import json
from pathlib import Path
import time

from CycleContext import Load
from OperationFields import Require


def Created(pid):
    from ctypes import windll
    import win32api
    handle = win32api.OpenProcess(0x1000, False, pid)
    try:
        times = [c_ulonglong() for _ in range(4)]
        Require(windll.kernel32.GetProcessTimes(int(handle), *(byref(v) for v in times)), "missing process times")
        return times[0].value
    finally:
        handle.Close()


def Acknowledge(folder, guard):
    import win32gui
    import win32process
    admission = Load(folder / "Admission.json")
    Require(admission["request"]["snapshot"] == sha256((guard/"Status.json").read_bytes()).hexdigest(),
            "old native attempt")
    claims = guard/"ProgressCapture"
    entries = [Load(p) for p in claims.glob("*.json")]
    Require(dict(admission,folder=str(folder)) in entries, "missing owner claim")
    for attached in (folder/"Native").rglob("Attached.json"):
        Require(attached.resolve(strict=True).is_relative_to(folder), "redirected process receipt")
        proof=Load(attached)
        pid=proof["pid"]
        if not isinstance(pid,int) or pid<=0:
            continue
        def Inspect(window,_):
            if (win32process.GetWindowThreadProcessId(window)[1]!=pid or not win32gui.IsWindowVisible(window)
                    or win32gui.GetClassName(window)!="#32770" or win32gui.GetWindowText(window)!="SOLIDWORKS Design"):
                return True
            controls=[]
            def Child(h,_):
                controls.append((h,win32gui.GetClassName(h),win32gui.GetWindowText(h)))
                return True
            win32gui.EnumChildWindows(window,Child,None)
            buttons=[(h,t) for h,k,t in controls if k=="Button"]
            text=[t for _,k,t in controls if k=="Static" and t]
            if (text!=["SOLIDWORKS is out of memory! SOLIDWORKS is now terminating."]
                    or len(buttons)!=1 or buttons[0][1]!="OK"):
                return True
            marker=folder/("Fatal-"+str(pid)+"-"+str(proof["created"])+".json")
            if marker.exists() or (guard/"Stop.json").exists() or Created(pid)!=proof["created"]:
                return True
            button=buttons[0][0]
            Require(win32process.GetWindowThreadProcessId(button)[1]==pid and win32gui.GetParent(button)==window
                    and win32gui.GetDlgCtrlID(button) in (1,2), "changed fatal notice")
            with marker.open("x", encoding="utf-8") as f:
                json.dump(dict(pid=pid,created=proof["created"],time=time.time(),reason=text[0],
                               status="fatal_notice",native_acceptance="not_established"),f)
            if (Created(pid)==proof["created"] and win32process.GetWindowThreadProcessId(button)[1]==pid
                    and win32gui.GetWindowText(button)=="OK" and not (guard/"Stop.json").exists()):
                win32gui.PostMessage(button,0xF5,0,0)
            return True
        win32gui.EnumWindows(Inspect,None)
