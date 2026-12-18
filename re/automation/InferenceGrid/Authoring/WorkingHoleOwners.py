# SPDX-License-Identifier: MIT
"""Bind a single pinned qualification policy to the existing hole owners."""
from hashlib import sha256
import json
from pathlib import Path

LIMITS={"termination":2,"depth":4,"support":4}


def Bind(learning,guard,snapshot,revision):
    spec=learning["hole_qualification_owner"]
    result={k:v for k,v in learning.items() if k!="hole_qualification_owner"}
    keys={f"hole_{kind}_owner" for kind in LIMITS}
    if keys.intersection(result):
        raise ValueError("use one hole owner configuration")
    if not isinstance(spec,dict) or set(spec)!={"automatic","qualification_only","config","sha256","directory","budgets"}:
        raise ValueError("invalid hole qualification configuration")
    budgets=spec["budgets"]
    if (type(spec["automatic"]) is not bool or spec["qualification_only"] is not True
            or not isinstance(budgets,dict) or set(budgets)!=set(LIMITS)
            or any(type(budgets[k]) is not int or not 0<=budgets[k]<=limit for k,limit in LIMITS.items())):
        raise ValueError("invalid hole qualification allowances")
    config=Path(spec["config"])
    base=Path(spec["directory"])
    guard=Path(guard)
    if (not config.is_absolute() or config.resolve(strict=True)!=config or config.parent!=guard
            or not base.is_absolute() or base.resolve(strict=True)!=base or not base.is_dir()
            or base.is_relative_to(guard) or base.is_relative_to(Path(__file__).resolve().parents[4])):
        raise ValueError("hole configuration or output redirected")
    raw=config.read_bytes()
    if sha256(raw).hexdigest()!=spec["sha256"]:
        raise ValueError("hole configuration changed")
    settings=json.loads(raw)
    if not isinstance(settings,dict):
        raise ValueError("invalid capture settings")
    active=spec["automatic"] and any(budgets.values())
    if active:
        status=guard/"Status.json"
        if (settings.get("capture_revision")!=revision or settings.get("capture_root") is None
                or Path(settings["capture_root"])!=Path(__file__).resolve().parents[4]
                or status.resolve(strict=True)!=status or sha256(status.read_bytes()).hexdigest()!=snapshot):
            raise ValueError("hole runner or capture guard changed")
    for kind,budget in budgets.items():
        name="hole_"+kind+"_qualification"
        if spec["automatic"] and budget and (settings.get(name+"_capture_authorized") is not True
                or type(settings.get(name+"_budget")) is not int or settings[name+"_budget"]!=budget):
            raise ValueError(kind+" allowance differs from pinned capture policy")
    for kind,budget in budgets.items():
        directory=base/kind
        if directory.is_symlink() or directory.resolve()!=directory:
            raise ValueError("redirected qualification directory")
        if active and budget:
            directory.mkdir(exist_ok=True)
        if not directory.exists() and not (active and budget):
            ledger=guard/"ProgressCapture"/("Hole"+kind.title()+"Owner.sqlite3")
            if ledger.exists() or ledger.is_symlink():
                raise ValueError(kind+" owner directory missing for existing reservation")
            continue
        if not directory.is_dir() or directory.resolve(strict=True)!=directory:
            raise ValueError("qualification directory unavailable")
        result["hole_"+kind+"_owner"]=dict(config=str(config),sha256=spec["sha256"],
            directory=str(directory),capture_budget=budget,automatic=spec["automatic"] and budget>0,
            qualification_only=True)
    return result
