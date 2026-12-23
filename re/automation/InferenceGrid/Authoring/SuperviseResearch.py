# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import closing
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

from CycleContext import Load
from OperationFields import Require
from RetainedCycle import Clean, Publish, ReadBytes, ROOT
from Records import digest

GAP_RECHECK_SECONDS = 30


def Busy(path):
    if not path.exists():
        return False
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=0)) as db:
            db.execute("BEGIN EXCLUSIVE")
            return False
    except sqlite3.OperationalError as error:
        if error.sqlite_errorcode in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            return True
        raise


def Start(name, spec, guard, output):
    root = Path(spec["root"]).resolve(strict=True)
    config = guard / spec["config"]
    Require(sha256(ReadBytes(config)).hexdigest() == spec["config_sha256"], "settings changed")
    Clean(root, spec["revision"])
    script = root / "re/automation/InferenceGrid/Authoring" / spec["script"]
    args = [sys.executable, "-B", script, config]
    if name in ("repair", "draft"):
        args.append(spec["revision"])
        if name == "draft":
            args.append("draft")
    with (output / (name + ".log")).open("ab") as log:
        return subprocess.Popen(args, cwd=root, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def Dashboard(output, state):
    rows = []
    for name, info in state["workers"].items():
        rows.append("<tr>" + "".join("<td>" + escape(str(text)) + "</td>" for text in
                    (name, info["state"], info["summary"], info.get("detail", ""))) + "</tr>")
    page = """<!doctype html><meta charset=utf-8><meta http-equiv=refresh content=30>
<title>SOLIDWORKS research</title><style>
body{max-width:1060px;margin:6vh auto;padding:16px;background:#f4f7f8;color:#142633;font:16px/1.5 system-ui}
table{width:100%;border-collapse:collapse;background:white}td,th{text-align:left;padding:14px;border-bottom:1px solid #dae5e8}
th{background:#123851;color:white}td:first-child{font-weight:bold}p{color:#37556b}
</style><main><h1>SOLIDWORKS research</h1><p>""" + escape(time.strftime("%Y-%m-%d %H:%M:%S %Z")) + """
</p><table><thead><tr><th>Worker</th><th>State</th><th>Evidence</th><th>Current scope</th></tr></thead>
<tbody>""" + "".join(rows) + """</tbody></table>
<p>File counts overlap between workers. A measured field does not qualify an entire feature.</p></main>"""
    tmp = output / "Dashboard.tmp"
    tmp.write_text(page, encoding="utf-8")
    try:
        tmp.replace(output / "Dashboard.html")
    except PermissionError:
        pass


def Summary(name, report):
    if name == "replay":
        return f"{report.get('files',0)} files replayed, {report.get('verified_cases',0)} measured cases"
    if name == "operations":
        return f"{len(report.get('rules',{}))} recipes, {report.get('deployed_files',0)} subsequent files"
    if name == "resolved":
        solved = report.get("active",{})
        return f"{len(solved)} recovered groups, {sum(x['projected'] for x in solved.values())} depth reads, {len(report.get('held',{}))} held"
    if name == "collision":
        active=report.get("active",{})
        return f"{sum(x['files'] for x in active.values())} recovered saves, {sum(x['controls'] for x in active.values())} control saves, {len(report.get('held',{}))} held"
    if name == "switches":
        return f"{len(report.get('active',{}))} switch groups, {len(report.get('held',{}))} gaps"
    if name == "experiments":
        results=report.get("outcomes",{}).values()
        verified=sum(r["files"] for r in results if r["status"]=="verified")
        held=sum(r["status"]=="held" for r in results)
        return f"{report.get('planned',0)} assessments, {verified} verified saves, {held} held"
    if name == "dimensions":
        return f"{report.get('files',0)} files, {report.get('measurements',0)} driving lengths, {len(report.get('held',{}))} held"
    if name == "precision":
        return f"{report.get('compared',0)} checked, {report.get('recovered',0)} missing lengths recovered"
    if name in ("learning", "diameter"):
        active = report.get("active", {})
        return f"{len(active)} learned rules, {sum(r['verified_files'] for r in active.values())} files checked"
    if name in ("native", "arcs"):
        results = report.get("challenges", {}).values()
        return f"{sum(x['status']=='verified' for x in results)} verified challenges, {sum(x['files'] for x in results)} saves"
    kind = "draft" if name == "draft" else "fillet"
    return f"{report.get('matched',0)} repaired {kind} reads"


def Work(name, spec, guard, directory, children, attempts, token, observed):
    path = Path(spec["progress"])
    report = Load(path) if path.exists() else {}
    result = dict(summary=Summary(name, report), detail=report.get("current") or "")
    if report.get("held") and name in ("precision", "diameter"):
        result["detail"] = str(report["held"])[:160]
    if (name=="experiments" and os.name=="nt" and Busy(Path(spec["lock"]))
            and Busy(guard/"ProgressCapture/Owner.sqlite3")):
        import pywintypes
        from FatalNotice import Acknowledge
        for admission in Path(spec["receipts"]).glob("*/Admission.json"):
            if not (admission.parent/"Outcome.json").exists():
                try:
                    Acknowledge(admission.parent,guard)
                except (OSError,ValueError,KeyError,RuntimeError,TypeError,pywintypes.error) as error:
                    result["detail"]=str(error)[:160]
    if spec.get("predecessor") and Busy(Path(spec["predecessor"])):
        return dict(result, state=report.get("status") if report.get("status") in ("drained", "active", "held") else "running")
    child = children.get(name)
    if child is not None and child.poll() is None:
        return dict(result, state="running", pid=child.pid)
    if Busy(Path(spec["lock"])):
        observed.add(name)
        return dict(result, state="running")
    trigger = None
    if name=="collision":
        parent=Load(Path(spec["parent"]))
        if parent["status"]!="drained":
            return dict(result,state="awaiting experiment")
        trigger=digest(parent["outcomes"])
    if name == "resolved":
        parent = Load(Path(spec["parent"]))
        if parent["status"]!="drained" and not parent["held"] and report.get("active"):
            return dict(result,state="awaiting parent replay")
        trigger = digest(parent["held"])
    if name == "experiments":
        from DispatchEvidence import Trigger
        trigger = Trigger(Load(guard / spec["config"]))
    terminal = (report.get("status") in ("drained", "active", "held")
                and (trigger is None or report.get("trigger")==trigger))
    if terminal and (name in observed or report.get("snapshot") == token or spec.get("snapshot") == token):
        return dict(result, state=report["status"])
    if name in ("native", "arcs", "experiments") and Busy(guard / "ProgressCapture/Owner.sqlite3"):
        return dict(result, state="waiting for native owner")
    if name in ("repair", "draft") and not report:
        parent = Path(Load(guard / "FieldCycle.json")["output"]) / "Progress.json"
        key = "draft-neutral" if name == "draft" else "fillet-constant"
        if not parent.exists() or key not in Load(parent).get("held", {}):
            return dict(result, state="awaiting withdrawal")
    count = sum(1 for p in Path(spec["receipts"]).glob("*.json") if len(p.stem) == 64)
    if name in ("native", "arcs") and any(p.parent.joinpath("Admission.json").exists() and
                                not p.parent.joinpath("Report.json").exists()
                                for p in Path(spec["receipts"]).glob("*/ProgressCaptureRequest.json")):
        return dict(result, state="held", detail="inspect outstanding native admission")
    marker = dict(snapshot=token, revision=spec["revision"], count=count)
    if trigger is not None:
        marker["trigger"] = trigger
    if attempts.get(name) == marker:
        return dict(result, state="held", detail="no progress after recovery")
    attempts[name] = marker
    Publish(directory / "Attempts.json", attempts)
    children[name] = Start(name, spec, guard, directory)
    observed.add(name)
    return dict(result, state="starting", pid=children[name].pid)


def Readback(config, settings, output, children, attempts):
    child = children.get("readback")
    if child is not None and child.poll() is None:
        return dict(state="running", summary="projecting challenge archives")
    directory = Path(settings["challenge_reports"]).resolve(strict=True)
    reports = sorted(directory.glob("*/Report.json"))
    if not reports:
        return dict(state="held", summary="no challenge reports")
    registry = Load(output / "Rules.json")
    Require(registry.get("config") == digest(settings), "unavailable registry")
    evidence = []
    for path in reports:
        Require(path.resolve().is_relative_to(directory), "external report")
        report = Load(path)
        sources = []
        for archive in report["archives"]:
            source = Path(archive["path"]).resolve()
            Require(source.is_relative_to(path.parent.resolve()), "external archive")
            sources.append(sha256(ReadBytes(source)).hexdigest() if source.is_file() else None)
        evidence.append((str(path), digest(report), sources))
    token = digest(dict(registry=registry, reports=evidence))
    destination = output / ("Readback-" + token)
    receipt = destination / "Readback.json"
    if receipt.exists():
        batch = Load(receipt)
        Require(batch["registry"] == digest(registry) and batch["revision"] == settings["revision"],
                "stale readback")
        rows = batch["results"]
        Require(rows, "empty readback")
        count = sum(row["status"] == "projected" for row in rows)
        return dict(state="research" if count == len(rows) else "held",
                    summary=f"{count} projections, {len(rows)-count} held")
    if attempts.get("readback") == token:
        return dict(state="held", summary="no progress after readback")
    attempts["readback"] = token
    Publish(output / "Attempts.json", attempts)
    with (output / "Readback.log").open("ab") as log:
        children["readback"] = subprocess.Popen(
            [sys.executable, "-B", Path(__file__).with_name("ReadChallenges.py"),
             config, directory, destination, ROOT], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return dict(state="starting", summary="projecting challenge archives")


def Replay(config, settings, output, children, attempts):
    child = children.get("retained_replay")
    if child is not None and child.poll() is None:
        return dict(state="running", pid=child.pid, summary="comparing retained archives")
    from DecodeRegistry import Prepare, Restore
    typed = None
    options = []
    if "typed_offset" in settings:
        spec = settings["typed_offset"]
        Require(isinstance(spec, dict) and set(spec) == {"reader", "revision"}
                and isinstance(spec["reader"], str) and Path(spec["reader"]).is_absolute()
                and isinstance(spec["revision"], str) and len(spec["revision"]) == 40,
                "typed offset requires an absolute reader and a full revision")
        typed = Path(spec["reader"]).resolve(strict=True), spec["revision"]
        options = ["--typed-offset-reader", str(typed[0]), "--typed-offset-revision", typed[1]]
    identity, plans, _, bound, _, _ = Prepare(config, typed)
    Require(bound == settings and identity["revision"] == settings["revision"], "replay configuration changed")
    token = digest(identity)
    target = output / ("Replay-" + token)
    progress = target / "Progress.json"
    if Busy(target / "Owner.sqlite3"):
        return dict(state="running", summary="retained replay already owned")
    completed = 0
    if progress.exists():
        report = Load(progress)
        _, receipts, counts, _ = Restore(target, identity, plans)
        completed = len(receipts)
        if report["status"] == "drained":
            total = sum(len(rows) for _, _, _, rows in plans)
            compared = counts["compared"]
            Require(total == completed and report["missing"] == [k for k,_,_,rows in plans if not rows]
                    and set(receipts) == {p.name for p in target.glob("*.json") if p != progress},
                    "incomplete retained replay")
            complete = compared == total and not report["unsupported"] and not report["missing"]
            return dict(state="drained" if complete else "held", detail=str(progress),
                        summary=f"{compared}/{total} retained comparisons, {len(report['unsupported'])} unsupported")
    marker = dict(token=token, completed=completed)
    if attempts.get("retained_replay") == marker or (target.exists() and not completed):
        return dict(state="held", summary="no progress after retained replay")
    attempts["retained_replay"] = marker
    Publish(output / "Attempts.json", attempts)
    with (output / "RetainedReplay.log").open("ab") as log:
        children["retained_replay"] = subprocess.Popen(
            [sys.executable, "-B", Path(__file__).with_name("DecodeRegistry.py"), config, target, *options, *(["--resume"] if completed else [])],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return dict(state="starting", summary="comparing retained archives")


def Qualification(config, settings, output, children, attempts):
    name = "independent_cohort"
    child = children.get(name)
    if child is not None and child.poll() is None:
        return dict(state="running", pid=child.pid, summary="checking independent native evidence")
    spec = settings[name]
    source = Path(spec["config"]).resolve(strict=True)
    raw = ReadBytes(source)
    Require(sha256(raw).hexdigest() == spec["sha256"], "cohort settings changed")
    policy = json.loads(raw)
    Require(policy["snapshot"] == settings["snapshot"] and policy["revision"] == settings["revision"]
            and Path(policy["supervisor"]).resolve(strict=True).parent == config.parent,
            "different native guard or runner")
    mode = spec["mode"]
    Require(mode in ("prepare","capture","resume"), "invalid independent capture mode")
    path = Path(spec["output"])
    Require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent,
            "invalid independent evidence directory")
    result = path / "Validation.json"
    if result.exists():
        raw = ReadBytes(result)
        verdict = json.loads(raw)
        Require(verdict["baseline"] == policy["baseline"]
                and verdict["snapshot_sha256"] == sha256(ReadBytes(path / "Snapshot.json")).hexdigest()
                and Path(verdict["snapshot"]).resolve(strict=True) == path / "Snapshot.json",
                "different qualification evidence")
        passed = sorted(verdict["qualified"])
        held = sorted(verdict["held"])
        Require(not set(passed).intersection(held) and (passed or held), "invalid qualification roster")
        return dict(state="held" if held else "research", summary=f"validation reports {len(passed)} qualified rules, {len(held)} held",
                    qualified=passed, held=held, detail=str(result), validation_sha256=sha256(raw).hexdigest())
    snapshot = path / "Snapshot.json"
    if mode == "prepare" and snapshot.exists():
        prior = Load(snapshot)
        Require(prior["baseline"] == policy["baseline"] and prior["status"] == "prepared", "incomplete preparation")
        return dict(state="research", summary="independent cases prepared", detail=str(snapshot))
    if Busy(config.parent / "ProgressCapture" / "Owner.sqlite3"):
        return dict(state="waiting for native owner", summary="independent capture owner busy")
    marker = digest(dict(spec=spec, snapshot=settings["snapshot"]))
    if attempts.get(name) == marker or (path.exists() and mode != "resume"):
        return dict(state="held", summary="inspect previous independent admission", detail=str(path))
    Require(mode != "resume" or snapshot.is_file(), "missing recovery checkpoint")
    attempts[name] = marker
    Publish(output / "Attempts.json", attempts)
    with (output / "Qualification.log").open("ab") as log:
        children[name] = subprocess.Popen(
            [sys.executable, "-B", Path(__file__).with_name("IndependentCohort.py"), source, path, "--"+mode,spec["sha256"]],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return dict(state="starting", summary="checking independent native evidence")


def FieldRead(name, spec, settings, output, children, attempts, finished, cohort):
    child = children.get(name)
    if child is not None and child.poll() is None:
        return dict(state="running", pid=child.pid, summary="rechecking independent field evidence")
    source = Path(spec["source"]).resolve(strict=True)
    root = Path(spec["root"]).resolve(strict=True)
    Clean(root, spec["revision"])
    raw = ReadBytes(source, 256*1024*1024)
    Require(sha256(raw).hexdigest() == spec["source_sha256"], "changed part source")
    slot = spec.get("slot","auto")
    build = spec.get("build","auto")
    if "validation" in spec:
        validation = Path(spec["validation"]).resolve(strict=True)
        binding = spec["validation_sha256"]
    else:
        policy = settings["independent_cohort"]
        validation = Path(policy["output"]) / "Validation.json"
        Require(cohort.get("detail") == str(validation) and cohort.get("qualified")
                and (slot=="auto" or slot in cohort["qualified"]),
                "current supervisor has no verified cohort for this field")
        binding = cohort["validation_sha256"]
    proof = ReadBytes(validation)
    Require(sha256(proof).hexdigest()==binding,"validation changed")
    report = json.loads(proof)
    eligible = set(report["qualified"]) - set(report["held"])
    Require(report["baseline"] == spec["baseline"] and eligible and (slot=="auto" or slot in eligible),
            "no independent qualification for " + slot)
    token = digest(dict(spec=spec, proof=binding, supervisor=digest(settings)))
    if name in finished:
        prior = finished[name]
        Require(prior["token"] == token and sha256(ReadBytes(Path(prior["detail"]))).hexdigest()==prior["sha256"],
                "completed field receipt changed")
        return prior
    destination = output / ("Field-" + token + ".json")
    temporary = output / ("Checking-" + token + ".json")
    if child is None:
        if any(k.startswith('qualified_read_') and v.poll() is None for k,v in children.items()):
            return dict(state='running',summary='waiting for previous independent read')
        if attempts.get(name) == token or temporary.exists():
            return dict(state="held", summary="unchanged failed or interrupted field read")
        attempts[name] = token
        Publish(output / "Attempts.json", attempts)
        script = root/"re/automation/InferenceGrid/Authoring/Independent/QualifiedRead.py"
        with (output / ("Field-" + token + ".log")).open("ab") as log:
            children[name] = subprocess.Popen([sys.executable, "-B", script, "--store", spec["store"],
                "--validation", validation, "--baseline", spec["baseline"], "--slot", slot,
                "--build", build, "--source", source, "--output", temporary], cwd=root,
                stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return dict(state="starting", summary="verifying " + slot)
    Require(child.returncode==0 and attempts.get(name)==token, "field verification failed or evidence changed")
    value = Load(temporary)
    if slot=="auto":
        route = value["selection"]
        profiles = route["training"]
        matches = [key for key, proof in profiles.items() if route["shape"] in proof["shapes"]]
        Require(route["source"]==spec["source_sha256"] and route["validation_sha256"]==binding
                and set(profiles)==eligible and matches==[value["slot"]]
                and all(len(row["cases"])==len(set(row["cases"]))==2 for row in profiles.values()),
                "incomplete or ambiguous training selection")
        slot = value["slot"]
    if build=="auto":
        measured = value["measured_source"]
        build = measured["build"]
        Require(isinstance(build,str) and build and build!="auto"
                and measured["archive"]==spec["source_sha256"]
                and measured["exposure"]=="training"
                and measured["fields"]==sorted(value["fields"])
                and len(measured["source"])==3 and measured["source"][0].startswith("solidworks:")
                and all(isinstance(h,str) and len(h)==64 and all(c in "0123456789abcdef" for c in h)
                        for h in (measured["checkpoint"],measured["native"],*measured["source"][1:])),
                "invalid retained build evidence")
    Require(value["scope"]=="registered_fields_only","unexpected projection scope")
    Require(value["revision"]==spec["revision"] and value["slot"]==slot and value["source"]==spec["source_sha256"]
            and value["baseline"]==spec["baseline"] and value["build"]==build
            and value["validation_sha256"]==binding and value["rule"]==report["qualified"][slot]["rule"]
            and value["portable_complete"] is False and value["native_acceptance"]=="not_established"
            and value["fields"] and value["independent_cases"]>=2, "invalid field projection")
    if destination.exists():
        Require(ReadBytes(destination)==ReadBytes(temporary),"changed repeated projection")
        temporary.unlink()
    else:
        temporary.rename(destination)
    attempts.pop(name)
    Publish(output/"Attempts.json",attempts)
    finished[name] = dict(state="research",summary=f"{slot}: {len(value['fields'])} independently checked fields",
                          token=token,detail=str(destination),sha256=sha256(ReadBytes(destination)).hexdigest())
    return finished[name]


def Parts(config, settings, output, children, attempts):
    key = "part_reads"
    child = children.get(key)
    index = output/"Parts.json"
    token = digest(settings)
    if child is not None and child.poll() is None:
        return dict(state="running",pid=child.pid,summary="comparing independent part sessions")
    if child is None or child.returncode != 0:
        marker = dict(config=token, count=0)
        active = False
        if index.exists():
            checkpoint = Load(index)
            rows = checkpoint["entries"]
            Require(checkpoint["config"] == token and len(rows) <= checkpoint["total"],
                    "foreign part checkpoint")
            marker["count"] = len(rows)
            active = checkpoint["status"] == "running"
        previous = attempts.get(key)
        if previous is not None:
            Require(previous["config"] == token and marker["count"] > previous["count"],
                    "unchanged stalled part roster, inspect Parts.log")
        if child is not None:
            Require(previous is not None and active,
                    "part session failed outside active roster")
        Require(not Busy(output/"Parts.sqlite3"), "part session still owned")
        attempts[key] = marker
        Publish(output/"Attempts.json",attempts)
        with (output/"Parts.log").open("ab") as log:
            if child is not None:
                log.write(f"Recovering after exit {child.returncode} at {marker['count']} part checkpoints\n".encode())
                log.flush()
            children[key]=subprocess.Popen([sys.executable,"-B",Path(__file__).with_name("PartReads.py"),config,token],
                cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return dict(state="starting",pid=children[key].pid,summary="checking pinned part roster")
    report = Load(index)
    rows=report["entries"]
    count=sum(row["state"]=="research" for row in rows.values())
    Require(report["status"]=="settled" and report["config"]==token and len(rows)==report["total"]
            and count==report["verified"] and report["portable_complete"] is False
            and report["native_acceptance"]=="not_established","invalid part receipt roster")
    if key in attempts:
        attempts.pop(key)
        Publish(output/"Attempts.json",attempts)
    return dict(state="research" if count==len(rows) else "held",detail=str(index),
                summary=f"{count}/{len(rows)} paired part documents, unqualified")


def ComponentCheck(settings, workers, output):
    from AssemblyReads import Hash
    parts = settings["part_reads"]
    assemblies = settings["assembly_reads"]
    Require(all(parts[k] == assemblies[k] for k in ("revision","manifest_sha256","root")),
            "component comparison requires the same reader and corpus")
    index = Load(output/"Parts.json")
    Require(index["config"]==digest(settings) and index["status"]=="settled", "part roster not settled")
    results = {}
    seen = set()
    for key, worker in workers.items():
        if not key.startswith("assembly_read_") or worker["state"]!="research":
            continue
        folder = Path(worker["detail"]).parent
        receipt = folder/"receipt.json"
        marker = Load(output/("Verified-"+folder.name.removeprefix("Assembly-")+".json"))["result"]
        Require(Hash(receipt)==marker["receipt"] and Hash(folder/"document.json")==marker["document"],
                "assembly changed before component check")
        report = json.loads(ReadBytes(receipt,256*1024*1024))
        for item in report["linked_sources"]:
            source = item["source"]
            if source["format_id"]!="solidworks.sldprt":
                continue
            name = source["path"]
            row = index["entries"].get(name,{})
            identity = digest([worker["source"],item["path"]])
            Require(identity not in results, "duplicate component reference")
            match = False
            if row.get("state")=="research":
                root = output/("Part-"+row["token"])/"First"
                proof = row["result"]
                match = (item["digest_serialization"]=="compact_sorted_json_ensure_ascii"
                         and item["document_sha256"]==proof["linked_sha256"]
                         and source["sha256"]==proof["source_sha256"]
                         and Hash(root/"document.json")==proof["document"]
                         and Hash(root/"receipt.json")==proof["receipt"])
            results[identity]=dict(assembly=worker["source"], component=name, path=item["path"],
                                   digest=item["document_sha256"], matched=match)
            if match:
                seen.add(name)
    total = len(results)
    matched = sum(r["matched"] for r in results.values())
    path = output/"ComponentChecks.json"
    Publish(path,dict(config=digest(settings),results=results,unique=len(seen),matched=matched,
                      native_acceptance="not_established",portable_complete=False))
    return dict(state="research" if total and matched==total else "held",detail=str(path),
                summary=f"{matched}/{total} component links match {len(seen)} standalone parts")


def DrainAdvice(children):
    child = children.get("projection_advice")
    if child is not None and child.poll() is None:
        child.advice_stop.touch(exist_ok=True)
        child.wait()


def ProjectionAdvice(config, settings, approved, output, children, attempts):
    name = "projection_advice"
    child = children.get(name)
    if (config.parent / "Pause.json").exists():
        DrainAdvice(children)
        raise ValueError("projection advice paused")
    if child is not None and child.poll() is None:
        return dict(state="running", pid=child.pid, summary="checking training experiments")
    Require(approved and sha256(ReadBytes(config)).hexdigest() == approved and Load(config) == settings,
            "operator approval of exact supervisor settings required")
    source = config.parent / "ProjectionAdvice.json"
    pin = settings["projection_advice_sha256"]
    Require(sha256(ReadBytes(source)).hexdigest() == pin, "projection advice configuration changed")
    path = output / f"ProjectionAdvice-{pin}.json"
    key = name + "-" + pin
    if key not in attempts:
        Require(not path.exists() and not path.is_symlink(), "unowned advice output")
        attempts[key] = dict(settings=approved)
        Publish(output / "Attempts.json", attempts)
    attempt = attempts[key]
    Require(attempt["settings"] == approved and "failure" not in attempt
            and not path.with_suffix(".stop").exists(), "inspect projection advice attempt")
    if child is None:
        replay = "result" in attempt or path.exists()
        if "result" in attempt:
            Require(sha256(ReadBytes(path)).hexdigest() == attempt["result"],
                    "interrupted or changed recommendation")
        script = ROOT / "re/automation/Investigator/ProjectionAdvice.py"
        with (output / "ProjectionAdvice.log").open("ab") as log:
            children[name] = subprocess.Popen(
                [sys.executable, "-IB", script, source, path, "--config-sha256", pin,
                 "--supervisor", config, "--supervisor-sha256", approved,
                 *(["--replay-only"] if replay else [])],
                cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        children[name].advice_stop = path.with_suffix(".stop")
        return dict(state="starting", summary="checking registered projection pairs")
    if child is not None and child.returncode != 0:
        attempt["failure"] = child.returncode
        Publish(output / "Attempts.json", attempts)
        raise ValueError("inspect projection advice attempt")
    raw = ReadBytes(path)
    report = json.loads(raw)
    Require(report["config_sha256"] == pin and report["controller_revision"] == settings["revision"]
            and report["dispatch"] is False and report["native_acceptance"] == "not_established"
            and report["status"] in ("recommended", "held"), "invalid advisory result")
    value = sha256(raw).hexdigest()
    if child is not None and "result" not in attempt:
        attempt["result"] = value
        Publish(output / "Attempts.json", attempts)
    Require(attempt.get("result") == value, "interrupted or changed recommendation")
    return dict(state=report["status"], summary="training advice only", detail=str(path),
                sha256=value, charge=report["charge"])


def GapStop(children, attempts):
    from Processes import process_start, stop_orphan
    record = attempts.get("gap_progress", {})
    child = children.get("gap_progress")
    pid, start = record.get("pid"), record.get("start")
    if pid and start and process_start(pid, live=True) == start:
        if not stop_orphan(pid, start, 2, record.get("job_object")) and process_start(pid, live=True) == start:
            raise OSError("gap child could not be stopped")
    if child is not None:
        child.wait(timeout=10)
        if sys.platform == "win32":
            child.close()
        children.pop("gap_progress", None)
    ledger = Path(record.get("store", ".")) / "ledger.sqlite3"
    if pid and ledger.is_file():
        # a killed child can leave a journal that a read-only connection cannot roll back
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=rw", uri=True, timeout=2)) as db:
            exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='gap_sessions'").fetchone()
            rows = db.execute("SELECT pid,process_start,job_object FROM gap_sessions "
                              "WHERE owner_pid=? AND owner_start=? AND phase<>'published'", (pid, start)).fetchall() if exists else []
        for worker, identity, job in rows:
            if worker and identity and process_start(worker, live=True) == identity:
                if not stop_orphan(worker, identity, 2, job) and process_start(worker, live=True) == identity:
                    raise OSError("gap worker could not be stopped")
            if worker and identity and sys.platform != "win32":
                from Processes import group_running
                if group_running(worker):
                    raise OSError("gap worker group remains; inspect its identity")


def GapProgress(spec, guard, output, children, attempts, rechecks):
    from Processes import process_start, start_process
    Require(isinstance(spec, dict) and set(spec) == {"config", "sha256"}
            and isinstance(spec["config"], str) and Path(spec["config"]).is_absolute()
            and isinstance(spec["sha256"], str) and len(spec["sha256"]) == 64
            and all(c in "0123456789abcdef" for c in spec["sha256"]), "invalid gap settings")
    config = Path(spec["config"]).resolve(strict=True)
    raw = ReadBytes(config)
    Require(sha256(raw).hexdigest() == spec["sha256"], "gap settings changed")
    policy = json.loads(raw)
    intake = policy.get("intake") if isinstance(policy, dict) else None
    needed = ("store", "stop_marker") if intake else ("selection", "ranking", "store", "stop_marker")
    Require(isinstance(policy, dict) and all(isinstance(policy.get(k), str) and Path(policy[k]).is_absolute()
            for k in needed), "invalid gap paths")
    seen = None
    if intake:
        from Independent import GapIntake
        folder, intake_state = GapIntake.settings(intake)
        seen = GapIntake.listing(folder)
        batch = GapIntake.current(intake_state)
        policy.update({k: str((batch or intake_state) / (k.capitalize() + ".json")) for k in ("selection", "ranking")})
    Require(Path(policy["stop_marker"]).resolve() == (guard / "Stop.json").resolve(), "different gap stop marker")
    store = Path(policy["store"]).resolve()
    report_path = store / "GapProgress.json"
    record = attempts.get("gap_progress", {})
    child = children.get("gap_progress")
    if child is not None and child.poll() is None:
        return dict(state="running", pid=child.pid, summary="processing offline gaps",
                    exit=record.get("exit"), gap_progress_sha256=record.get("report_sha256"), wait=record.get("wait"))
    if child is None and record.get("pid") and process_start(record["pid"], live=True) == record.get("start"):
        return dict(state="running", pid=record["pid"], summary="waiting for identified gap child",
                    exit=record.get("exit"), gap_progress_sha256=record.get("report_sha256"), wait=record.get("wait"))
    interrupted = False
    if record.get("pid"):
        interrupted = child is None or child.returncode != 0
        if interrupted:
            GapStop(children, attempts)
        record["exit"] = child.returncode if child is not None else "unobserved"
        record.pop("pid")
        if child is not None:
            if sys.platform == "win32":
                child.close()
            children.pop("gap_progress", None)
        attempts["gap_progress"] = record
        Publish(output / "Attempts.json", attempts)
    report_raw = ReadBytes(report_path) if report_path.is_file() else None
    report = json.loads(report_raw) if report_raw else {}
    report_hash = sha256(report_raw).hexdigest() if report_raw else None
    files = {}
    for key in ("selection", "ranking"):
        path = Path(policy[key])
        files[key] = sha256(ReadBytes(path)).hexdigest() if path.is_file() else None
    for name in ("ledger.sqlite3", "ledger.sqlite3-wal"):
        path = store / name
        stat = path.stat() if path.is_file() else None
        files[name] = (stat.st_size, stat.st_mtime_ns) if stat else None
    trigger = digest(dict(config=spec["sha256"], files=files, stop=(guard / "Stop.json").exists()))
    if record.get("exit") is not None and not record.get("finished"):
        record.update(finished=True, trigger=trigger, report_sha256=report_hash, wait=report.get("wait"))
        attempts["gap_progress"] = record
        Publish(output / "Attempts.json", attempts)
    # Compared with the listing before the last wake started, so a part that arrives during a wake is not missed.
    changed = (record.get("trigger") != trigger or record.get("report_sha256") != report_hash
               or record.get("intake_seen") != seen)
    from Independent.GapProgress import worker_pins
    workers = record.get("workers")
    if not changed and time.monotonic() >= rechecks.get("intake", 0):
        # Sizes and times can stay equal while content, a ranking input or a worker changes, and a locked part can become readable.
        rechecks["intake"] = time.monotonic() + GAP_RECHECK_SECONDS
        changed = digest(sorted(worker_pins(policy).values())) != workers or bool(intake and GapIntake.pending(intake))
    if (not changed and record.get("exit") == 0 and report.get("status") == "waiting"
            and (report.get("discovery", {}).get("verified_results", 0)
                 or any(row.get("state") == "evidence_changed" for row in report.get("blocked", [])))):
        if "next" not in rechecks:
            rechecks["next"] = time.monotonic() + GAP_RECHECK_SECONDS
        elif time.monotonic() >= rechecks["next"]:
            from Independent.GapProgress import inputs, status, atomic
            cfg, paths, items, pin, _ = inputs(config)
            Require(pin["config"] == spec["sha256"], "gap settings changed")
            refreshed = status(paths["store"], items, cfg["workers"], paths["stop_marker"])
            rechecks["next"] = time.monotonic() + GAP_RECHECK_SECONDS
            if refreshed != report:
                atomic(report_path, refreshed)
                report = refreshed
                report_raw = ReadBytes(report_path)
                report_hash = sha256(report_raw).hexdigest()
                record.update(report_sha256=report_hash, wait=report.get("wait"))
                attempts["gap_progress"] = record
                Publish(output / "Attempts.json", attempts)
    progress = report.get("status") == "ready" and report_hash != record.get("before_sha256")
    retry = interrupted and record.get("recoveries", 0) < 1
    result = dict(state=report.get("status", "held"), summary="offline gap progress",
                  detail=str(report_path), exit=record.get("exit"), gap_progress_sha256=report_hash,
                  wait=report.get("wait"))
    if record and not (changed or progress or retry):
        if record.get("exit") not in (None, 0):
            result.update(state="held", summary="gap wake failed; inspect gap log")
        elif result["state"] == "ready" or not report:
            result.update(state="held", summary="unchanged gap wake; inspect gap log")
        return result
    recovery_count = record.get("recoveries", 0) + 1 if retry and not changed else 0
    args = [sys.executable, "-B", str(Path(__file__).with_name("Independent") / "GapProgress.py"),
            "--config", str(config), "wake"]
    with (output / "GapProgress.log").open("ab") as log:
        process, gate = start_process(args, str(ROOT), dict(os.environ), log, log, survives=True)
        try:
            start = process_start(process.pid, live=True)
            Require(start, "cannot establish gap child identity")
            record = dict(pid=process.pid, start=start, job_object=getattr(process, "job_name", None),
                          store=str(store), trigger=trigger, before_sha256=report_hash,
                          report_sha256=report_hash, wait=report.get("wait"), exit=record.get("exit"),
                          recoveries=recovery_count, finished=False, intake_seen=seen,
                          workers=digest(sorted(worker_pins(policy).values())))
            attempts["gap_progress"] = record
            Publish(output / "Attempts.json", attempts)
            Require(sha256(ReadBytes(config)).hexdigest() == spec["sha256"]
                    and not (guard / "Stop.json").exists(), "gap admission changed")
            if sys.platform == "win32":
                process.resume()
            else:
                os.write(gate, b"x")
                os.close(gate)
                gate = None
            children["gap_progress"] = process
        except BaseException:
            if gate is not None:
                os.close(gate)
            if sys.platform == "win32":
                process.close()
            else:
                process.wait(timeout=10)
            raise
    return dict(result, state="starting", pid=process.pid)


def Supervise(config, approved=None):
    settings = Load(config)
    Clean(ROOT, settings["revision"])
    guard = config.parent
    output = Path(settings["output"]).resolve(strict=True)
    raw = ReadBytes(guard / "Status.json")
    snapshot = sha256(raw).hexdigest()
    prior = json.loads(raw)
    Require(settings["snapshot"] == snapshot, "unreviewed guard snapshot")
    if (prior.get("status") not in ("settled","failed") or prior.get("pending_capture_batches") != 0
            or prior.get("reason") != "no eligible progress-qualified successor cohort"):
        return
    Require("projection_advice" not in settings["workers"], "reserved projection advice worker name")
    if "gap_progress" in settings:
        Require("gap_progress" not in settings["workers"], "reserved gap progress worker name")
    if Busy(output/"Supervisor.sqlite3"):
        live=Load(output/"Supervisor.json")
        Require(live["config"]==digest(settings) and live["snapshot"]==snapshot, "different active supervisor")
        return
    from contextlib import ExitStack
    with closing(sqlite3.connect(output / "Supervisor.sqlite3", timeout=0)) as owner, ExitStack() as cleanup:
        owner.execute("BEGIN EXCLUSIVE")
        saved = output / "Attempts.json"
        attempts = Load(saved) if saved.exists() else {}
        children = {}
        rechecks = {}
        cleanup.callback(DrainAdvice, children)
        if "gap_progress" in settings:
            cleanup.callback(GapStop, children, attempts)
        finished = {}
        observed = set()
        prior_run = output / "Supervisor.json"
        if prior_run.exists():
            last = Load(prior_run)
            if last["snapshot"] == snapshot and last["config"] == digest(settings):
                observed.update(key for key, info in last["workers"].items()
                                if info["state"] in ("drained", "active", "held"))
        state = dict(pid=os.getpid(), config=digest(settings), snapshot=snapshot,
                     workers={}, status="running", native_acceptance="not_established")
        if settings.get("document_index"):
            Publish(output/"Documents.json",dict(config=digest(settings),state="running",documents={}))
        while True:
            if ((guard / "Stop.json").exists() or ReadBytes(guard / "Status.json") != raw
                    or Load(config) != settings):
                DrainAdvice(children)
                state["status"] = "stopped"
                Publish(prior_run, state)
                return
            if "gap_progress" in settings:
                state["status"] = "running"
            for name, spec in settings["workers"].items():
                try:
                    state["workers"][name] = Work(name, spec, guard, output, children, attempts, snapshot, observed)
                except (KeyError, ValueError, TypeError, RuntimeError, OSError, sqlite3.Error, subprocess.CalledProcessError) as error:
                    state["workers"][name] = dict(state="held", summary="inspect evidence", detail=str(error)[:160])
            if "gap_progress" in settings:
                try:
                    state["workers"]["gap_progress"] = GapProgress(settings["gap_progress"], guard, output, children, attempts, rechecks)
                except (KeyError, ValueError, TypeError, RuntimeError, OSError, sqlite3.Error, subprocess.SubprocessError) as exc:
                    gap_child = children.get("gap_progress")
                    try:
                        GapStop(children, attempts)
                    except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError) as stop_error:
                        exc = RuntimeError(str(exc) + "; stop failed: " + str(stop_error))
                    record = attempts.get("gap_progress", {})
                    state["workers"]["gap_progress"] = dict(state="held", summary="inspect gap evidence", detail=str(exc)[:160],
                        exit=gap_child.returncode if gap_child is not None else record.get("exit"),
                        gap_progress_sha256=record.get("report_sha256"), wait=record.get("wait"))
            if settings.get("registry"):
                from ResearchRules import Index
                try:
                    rules = Index(settings, guard)
                    Publish(output / "Rules.json", rules)
                    if "experiments" in state["workers"] and "collision" in settings["workers"]:
                        recovered=[k for k,v in rules["rules"].items() if v["worker"]=="collision"]
                        if recovered:
                            state["workers"]["experiments"]["summary"] += f" at capture, {len(recovered)} subsequently resolved"
                    state["workers"]["projections"] = dict(state="research", summary=", ".join(sorted(rules["rules"])))
                except (KeyError, ValueError, TypeError, OSError) as exc:
                    Publish(output / "Rules.json", {})
                    state["workers"]["projections"] = dict(state="held", summary=str(exc)[:160])
            if settings.get("catalogue"):
                try:
                    from ScopePipeline import Refresh
                    Refresh(settings,Load(output/"Rules.json"),output,state)
                except (KeyError,ValueError,TypeError,OSError) as exc:
                    state["workers"]["catalogue"]=dict(state="held",summary=str(exc)[:160])
            if settings.get("challenge_reports"):
                try:
                    state["workers"]["readback"] = Readback(config, settings, output, children, attempts)
                except (KeyError, ValueError, TypeError, RuntimeError, OSError) as exc:
                    state["workers"]["readback"] = dict(state="held", summary=str(exc)[:160])
            if settings.get("retained_replay") is True:
                workers = state["workers"]
                if not any(workers[k]["state"] in ("running", "starting", "waiting for native owner")
                           for k in settings["workers"]):
                    try:
                        Require(settings.get("registry"), "retained replay needs a registry")
                        workers["retained_replay"] = Replay(config, settings, output, children, attempts)
                    except (KeyError, ValueError, TypeError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
                        workers["retained_replay"] = dict(state="held", summary=str(exc)[:160])
            if settings.get("independent_cohort"):
                workers = state["workers"]
                if not any(workers[k]["state"] in ("running", "starting", "waiting for native owner")
                           for k in settings["workers"]):
                    try:
                        workers["independent_cohort"] = Qualification(config, settings, output, children, attempts)
                    except (KeyError, ValueError, TypeError, RuntimeError, OSError, sqlite3.Error) as exc:
                        workers["independent_cohort"] = dict(state="held", summary=str(exc)[:160])
            if "field_expansion" in settings:
                from ExpandFields import Expand
                try:
                    state["workers"]["field_expansion"] = Expand(settings, output, children, attempts,
                        state["workers"].get("independent_cohort", {}))
                except (KeyError, ValueError, TypeError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
                    state["workers"]["field_expansion"] = dict(state="held", summary=str(exc)[:180])
            for number, request in enumerate(settings.get("field_reads", [])):
                label = "qualified_read_" + str(number)
                if "validation" not in request and state["workers"].get("independent_cohort",{}).get("state") in (
                        "running","starting","waiting for native owner"):
                    continue
                try:
                    state["workers"][label] = FieldRead(label,request,settings,output,children,attempts,finished, state["workers"].get("independent_cohort", {}))
                except (KeyError, ValueError, TypeError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
                    state["workers"][label] = dict(state="held",summary=str(exc)[:160])
            if "part_reads" in settings:
                try:
                    state["workers"]["part_reads"] = Parts(config,settings,output,children,attempts)
                except (KeyError, ValueError, TypeError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
                    state["workers"]["part_reads"] = dict(state="held",summary=str(exc)[:160])
            if "assembly_reads" in settings:
                from AssemblyReads import AssemblyReads
                try:
                    AssemblyReads(settings, state["workers"], output, children, attempts, finished)
                except (KeyError, ValueError, TypeError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
                    pending = any(k.startswith("assembly_read_") and c.poll() is None for k,c in children.items())
                    state["workers"]["assembly_inputs"] = dict(state="running" if pending else "held", summary=str(exc)[:160])
            if "projection_advice_sha256" in settings:
                try:
                    state["workers"]["projection_advice"] = ProjectionAdvice(
                        config, settings, approved, output, children, attempts)
                except (KeyError, ValueError, TypeError, RuntimeError, OSError) as exc:
                    state["workers"]["projection_advice"] = dict(state="held", summary=str(exc)[:160])
            advice = guard / "ResearchAdvice.sqlite3"
            calls = 0
            if advice.exists():
                with closing(sqlite3.connect(advice.as_uri() + "?mode=ro", uri=True)) as db:
                    calls = db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
            state["workers"]["advice"] = dict(state="gated", summary=f"{calls} runtime requests")
            state["updated"] = time.time()
            if not any(w["state"] in ("starting", "running", "waiting for native owner")
                       for w in state["workers"].values()):
                if "part_reads" in settings and "assembly_reads" in settings:
                    try:
                        Require("detail" in state["workers"]["part_reads"], "no verified part roster")
                        state["workers"]["component_checks"] = ComponentCheck(settings,state["workers"],output)
                    except (KeyError, ValueError, TypeError, RuntimeError, OSError) as exc:
                        state["workers"]["component_checks"] = dict(state="held",summary=str(exc)[:160])
                if "assembly_reads" in settings:
                    try:
                        from AssemblyCoverage import Run
                        state["workers"]["assembly_dependencies"]=Run(settings,state["workers"],output)
                    except (KeyError,ValueError,TypeError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
                        state["workers"]["assembly_dependencies"]=dict(state="held",summary=str(exc)[:160])
                if settings.get("document_index"):
                    from DecodeJob import collect
                    from AssemblyReads import Hash
                    report=collect(settings,state["workers"],output)
                    Clean(ROOT,settings["revision"])
                    if (guard/"Stop.json").exists() or ReadBytes(guard/"Status.json")!=raw or Load(config)!=settings:
                        state["status"]="stopped"
                        Publish(prior_run,state)
                        return
                    index=output/"Documents.json"
                    Publish(index,report)
                    state["workers"]["document_index"]=dict(state=report["state"],detail=str(index),
                        sha256=Hash(index),summary=f"{len(report['documents'])} paired documents, {len(report['holds'])} holds")
                state["status"] = "settled"
            Publish(prior_run, state)
            Dashboard(output, state)
            if state["status"] == "settled" and "gap_progress" not in settings:
                return state
            time.sleep(20)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("config", type=Path)
    parser.add_argument("--approved-settings-sha256")
    args = parser.parse_args()
    Supervise(args.config.resolve(strict=True), args.approved_settings_sha256)
