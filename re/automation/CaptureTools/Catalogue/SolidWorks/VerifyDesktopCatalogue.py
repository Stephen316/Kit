# SPDX-License-Identifier: MIT
from hashlib import sha256
from math import isfinite,isclose
from pathlib import Path


def VerifyReopenCopies(output, report, life, native):
    root = output.parent.resolve(strict=True)
    session = Path(life["session_directory"])
    if (session.parent != root or session.resolve(strict=True) != session
            or session.is_junction() or not session.name.startswith("second-")):
        raise ValueError("desktop catalogue reopen copies lack an owned session directory")
    roster = {Path(row["path"]): row["sha256"] for row in native["retained_documents"]}
    copies = set()
    retained = {}
    initial = {}
    for row in native["reopen_copies"]:
        source, copy = Path(row["source_path"]), Path(row["copy_path"])
        pin = row["sha256"]
        if (copy.parent != session or copy in copies or not source.is_relative_to(root)
                or source.is_relative_to(session) or copy.suffix != source.suffix
                or any(path.resolve(strict=True) != path or path.is_symlink() or path.is_junction()
                       or sha256(path.read_bytes()).hexdigest() != pin for path in (source, copy))
                or type(row["retained"]) is not bool or row["retained"] != (copy in roster)
                or (copy in roster and roster[copy] != pin)):
            raise ValueError("desktop catalogue reopen copy identity or bytes differ")
        copies.add(copy)
        destination = retained if row["retained"] else initial
        if source in destination:
            raise ValueError("desktop catalogue reopened the same file twice for one measurement")
        destination[source] = pin
    case = output.resolve(strict=True) / report["recipe_id"]
    for saved in report["saves"]:
        if retained.get(case / saved["file"]) != saved["sha256"]:
            raise ValueError("desktop catalogue verification roster lacks a saved case file")
    first = report["saves"][0]
    stock = Path(__file__).resolve().parents[5] / "re/solidworks/examples/.SLDPRT/example.SLDPRT"
    if initial.get(case / first["file"]) != first["sha256"] or roster.keys() - copies != {stock}:
        raise ValueError("desktop catalogue verification roster lacks its independent baseline reopen")


def VerifyDesktopCatalogue(output,report,owners,natives):
    if len(owners)!=2 or len(natives)!=2:
        raise ValueError("desktop catalogue requires both owned phase witnesses")
    for phase,owner,native in zip(("first","second"),owners,natives,strict=True):
        life=owner["lifetime"]
        count=native["documents_at_stop"]
        documents=native["retained_documents"]
        if (owner.get("exit_method")!="owned_force_stop" or owner["phase"]!=phase
            or owner["owned_process_exit_observed"] is not True or owner["forced_owned_cleanup"] is not True
            or life["exit_observed"] is not True or life["forced_stop"] is not True or "failure" in life
            or life["pid"]!=owner["pid"] or life["created"]!=owner["created"] or life["phase"]!=phase
            or life["manifest_sha256"]!=owner["manifest_sha256"]
            or native["pid"]!=owner["pid"] or native["nonce"]!=life["nonce"] or native["phase"]!=phase
            or native["initial_documents"]!=0 or native["background_control"] is not True
            or native["normal_exit_requested"] is not False or native["cleanup_errors"]!=[]
            or native["exit_method"]!="owned_force_stop" or "failure" in native
            or type(count) is not int or count<1 or count>life["planned_retained_documents"] or len(documents)!=count
            or len({row["path"].casefold() for row in documents})!=count
            or any(not isfinite(life[key]) for key in ("started","attached","ended"))
            or not life["started"]<=life["attached"]<=life["ended"]):
            raise ValueError("desktop catalogue owned force-stop evidence differs")
        if "standby_pool_size" in life:
            size=life["standby_pool_size"]
            started=(life["created"]-116444736000000000)/10_000_000
            if (type(size) is not int or not 0<=size<=4 or type(life["prestarted"]) is not bool
                or life["process_started"]!=started or started>life["attached"]
                or any(not isfinite(life[key]) or life[key]<0 for key in ("idle_seconds","standby_wait_seconds"))
                or (life["prestarted"] and (size==0 or started>life["started"]))
                or (not life["prestarted"] and life["idle_seconds"]!=0)):
                raise ValueError("desktop catalogue standby lifetime evidence differs")
        before,after=native["healthy_control_before"],native["healthy_control_after"]
        if (before["body_count"]<=0 or before["body_count"]!=after["body_count"]
            or before["native_sha256"]!=after["native_sha256"]
            or not isclose(before["volume_mm3"],after["volume_mm3"],rel_tol=1e-9,abs_tol=1e-6)
            or len(before["center_of_mass_mm"])!=3 or len(after["center_of_mass_mm"])!=3
            or any(not isclose(a,b,rel_tol=1e-9,abs_tol=1e-6) for a,b in zip(before["center_of_mass_mm"],after["center_of_mass_mm"],strict=True))):
            raise ValueError("desktop catalogue phase controls disagree")
        for row in documents:
            path=Path(row["path"])
            if not path.is_absolute() or path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=row["sha256"]:
                raise ValueError("desktop catalogue retained document hash differs")
    first,second=[owner["lifetime"] for owner in owners]
    if (owners[0]["pid"]==owners[1]["pid"] or owners[0]["created"]>=owners[1]["created"]
        or first["ended"]>second["started"] or first["nonce"]==second["nonce"]
        or owners[0]["manifest_sha256"]!=owners[1]["manifest_sha256"]
        or report["authoring_process_id"]!=owners[0]["pid"] or report["reopen_process_id"]!=owners[1]["pid"]):
        raise ValueError("desktop catalogue lacks independent fresh-process verification")
    case=str((output/report["recipe_id"]/(report["recipe_id"]+"-solidworks-baseline-a.SLDPRT")).resolve())
    if case.casefold() not in {row["path"].casefold() for row in natives[0]["retained_documents"]}:
        raise ValueError("desktop catalogue authoring roster lacks this case")
    if "standby_pool_size" in second:
        if "reopen_copies" not in natives[1]:
            raise ValueError("desktop catalogue verification lacks fresh reopen copy evidence")
        VerifyReopenCopies(output,report,second,natives[1])
        return
    roster={row["path"].casefold() for row in natives[1]["retained_documents"]}
    for saved in report["saves"]:
        if str((output/report["recipe_id"]/saved["file"]).resolve()).casefold() not in roster:
            raise ValueError("desktop catalogue verification roster lacks a saved case file")
