# SPDX-License-Identifier: MIT
"""Exercise gap exposure against real SQLite writers and selector processes, without CAD."""
from argparse import ArgumentParser
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE.parents[2]), str(ROOT / "src")]

from ExposureStore import ExposureStore
from GapExposure import Gather, RequireComplete


def Pin(path):
    return sha256(path.read_bytes()).hexdigest()


def WorkerPin(tokens):
    return dict(count=len(tokens), sha256=sha256(json.dumps(sorted(tokens), separators=(",", ":")).encode()).hexdigest())


def Store(path, snapshot, root, tokens, *, reserved=(), closed_wal=False):
    record = dict(control_exposure_version=2, registry=dict(snapshot=Pin(snapshot)), held={},
                  pins={str(snapshot): Pin(snapshot)}, gate={str(HERE / "CaseEvidence.py"): Pin(HERE / "CaseEvidence.py")},
                  manifests={str(root): []},
                  exposures={"worker": WorkerPin(tokens)})
    writer = ExposureStore(path)
    baseline = writer.Freeze(record, {"worker": tokens})
    if writer.Reserve("worker", reserved, "validation", all_or_none=True):
        raise ValueError("fixture reservation overlaps training")
    writer.db.execute("pragma wal_checkpoint(truncate)")
    if not closed_wal:
        writer.db.execute("pragma journal_mode=delete")
    writer.close()
    return baseline


def Cases(selection):
    return {case["identity"]: case for batch in selection["batches"].values() for case in batch.values()}


def Child(config):
    import GapExposure
    spec = json.loads(Path(config).read_bytes())
    if spec.get("change_during_read"):
        original = GapExposure._inventory
        def Changed(*args):
            value = original(*args)
            script = "import sqlite3,sys; d=sqlite3.connect(sys.argv[1]); d.execute(\"insert into exposure values ('other','case:' || ?,'validation')\",('f'*64,)); d.commit()"
            subprocess.run([sys.executable, "-B", "-c", script, spec["store"]], check=True)
            return value
        GapExposure._inventory = Changed
    if spec.get("change_history_during_read"):
        original = GapExposure._inventory
        def ChangedHistory(*args):
            value = original(*args)
            target = Path(spec["change_history_during_read"])
            stat = target.stat()
            raw = target.read_bytes()
            changed = raw.replace(b": ", b":\t", 1)
            if changed == raw or len(changed) != len(raw):
                raise ValueError("fixture cannot perform same-size JSON rewrite")
            target.write_bytes(changed)
            os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            return value
        GapExposure._inventory = ChangedHistory
    result = Gather(spec["store"], spec["baseline"], spec["snapshot"], spec["snapshot_sha256"],
                    capture_roots=spec["capture_roots"], archive_roots=spec["archive_roots"], selections=spec["selections"])
    if result["status"] == "complete" and spec.get("select"):
        from GapExperiments import Select
        from InferenceGrid.FeatureCatalogue import ReadCatalogue
        ranking = json.loads(Path(spec["ranking"]).read_bytes())
        catalogue = ReadCatalogue(ROOT / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json", None)
        result["cases"] = {key: value["tokens"] for key, value in Cases(Select(ranking, catalogue, RequireComplete(result))).items()}
    else:
        try:
            RequireComplete(result)
        except ValueError:
            result["independence"] = "held"
    print(json.dumps(result))


def Main(ranking, selection, run_dir=None):
    first = json.loads(selection.read_bytes())
    original = Cases(first)
    if len(original) < 2:
        raise ValueError("real selection has too few candidates")
    batches = first["batches"]
    probe = next(iter(next(v for k, v in batches.items() if k.endswith("-probe")).values()))
    holdout = next(iter(next(v for k, v in batches.items() if k.endswith("-holdout")).values()))
    tokens = sorted(set(probe["tokens"]))
    reserved = sorted(set(holdout["tokens"]))
    with tempfile.TemporaryDirectory(prefix="gap-exposure-") as temporary:
        work = Path(temporary)
        root = work / "History"
        root.mkdir()
        claims = root / "ProgressCapture"
        claims.mkdir()
        snapshot = work / "Status.json"
        snapshot.write_text('{"status":"settled"}\n', encoding="utf-8")
        db = work / "Exposure.sqlite3"
        baseline = Store(db, snapshot, root, tokens, reserved=reserved)
        spec = dict(store=str(db), baseline=baseline, snapshot=str(snapshot), snapshot_sha256=Pin(snapshot),
                    capture_roots=[str(claims)], archive_roots=[str(root)], selections=[], ranking=str(ranking), select=True)
        config = work / "Config.json"
        def run(changes=None):
            config.write_text(json.dumps(dict(spec, **(changes or {}))), encoding="utf-8")
            child = subprocess.run([sys.executable, "-B", str(HERE / "CheckGapExposure.py"), "--child", str(config)],
                                   capture_output=True, text=True, timeout=180)
            if child.returncode:
                raise ValueError("child process failed: " + child.stderr)
            return json.loads(child.stdout)
        before = Pin(db)
        # Failed and retired work still consumes its case, even without a complete receipt.
        retry = root / "Batches" / "Retired" / "retry-2" / "deep" / "Case17"
        retry.mkdir(parents=True)
        retry_case = next(c for c in original.values() if c["identity"] not in {probe["identity"], holdout["identity"]})
        (retry / "ConfiguredCase.json").write_text(json.dumps(retry_case["selection"]["case"]), encoding="utf-8")
        (retry / "old.SLDPRT").write_bytes(b"retained partial archive")
        claim = claims / "Retired" / "attempt"
        claim.mkdir(parents=True)
        claim_case = next(c for c in original.values() if c["identity"] not in {probe["identity"], holdout["identity"], retry_case["identity"]})
        from ProgressCapture import Admit
        claim_value = claim_case["selection"]["case"]
        admission = Admit(claim_value, {"case": claim_value, "discriminator": "fixture", "snapshot": Pin(snapshot)},
                          claim_value, "fixture-revision", "0" * 64)
        claim_path = claim / ("a" * 64 + ".json")
        claim_path.write_text(json.dumps(dict(admission, folder="unused")), encoding="utf-8")
        rejected_case = next(c for c in original.values() if c["identity"] not in {
            probe["identity"], holdout["identity"], retry_case["identity"], claim_case["identity"]})
        rejected = root / "Batches" / "Retired" / "rejected"
        rejected.mkdir(parents=True)
        (rejected / "Report.json").write_text(json.dumps(dict(case=rejected_case["selection"]["case"],
                                                               native_rejection="fixture rejection")), encoding="utf-8")
        result = run()
        excluded = {probe["identity"], holdout["identity"], retry_case["identity"], claim_case["identity"], rejected_case["identity"]}
        if result["status"] != "complete" or excluded.intersection(result["cases"]):
            raise ValueError("disclosed case was selected: " + str(result.get("reason")))
        if len(result["cases"]) != len(original):
            raise ValueError("next candidates were not selected")
        if Pin(db) != before:
            raise ValueError("read modified exposure database")
        closed = work / "ClosedWal.sqlite3"
        closed_baseline = Store(closed, snapshot, root, tokens, reserved=reserved, closed_wal=True)
        before_files = sorted((p.name, Pin(p)) for p in work.glob("ClosedWal.sqlite3*"))
        report = run({"store": str(closed), "baseline": closed_baseline, "select": False})
        after_files = sorted((p.name, Pin(p)) for p in work.glob("ClosedWal.sqlite3*"))
        if report["status"] != "complete" or before_files != after_files:
            raise ValueError("closed WAL store changed or was not readable: " + str(report.get("reason")))
        prior = work / "Selection.json"
        prior.write_text(json.dumps(first), encoding="utf-8")
        prior_report = run({"selections": [str(prior)], "select": False})
        prior_tokens = {t for c in original.values() for t in c["tokens"]}
        if prior_report["status"] != "complete" or not prior_tokens.issubset(prior_report["tokens"]):
            raise ValueError("prior selection was not completely inventoried")
        def held(change, label):
            report = run(dict(select=False, **change))
            if report["status"] != "held" or report.get("independence") != "held" or report.get("tokens") is not None:
                raise ValueError(label + " did not hold: " + str(report))
            return report["reason"]
        stray = retry / "another-case"
        stray.mkdir()
        (stray / "orphan.SLDPRT").write_bytes(b"unrelated archive")
        held({}, "unattributed nested archive")
        (stray / "orphan.SLDPRT").unlink()
        stray.rmdir()
        phase = retry / retry_case["selection"]["case"]["recipe"]
        phase.mkdir()
        (phase / "output.SLDPRT").write_bytes(b"recipe folder archive")
        if run(dict(select=False))["status"] != "complete":
            raise ValueError("archive in the case's recipe folder was not attributed")
        dangling = Path(str(closed) + "-wal")
        try:
            dangling.symlink_to(work / "missing-wal")
        except OSError:
            if os.name != "nt":
                raise
        else:
            if "sidecar" not in held({"store": str(closed), "baseline": closed_baseline}, "redirected WAL"):
                raise ValueError("redirected sidecar was not detected")
            dangling.unlink()
        if os.name == "nt":
            junction = work / "Junction"
            made = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(root)],
                                  capture_output=True, text=True)
            if made.returncode:
                raise ValueError("could not create Windows junction fixture: " + made.stderr)
            held({"archive_roots": [str(junction)]}, "junction root")
            junction.rmdir()
            nested = root / "Junction"
            made = subprocess.run(["cmd", "/c", "mklink", "/J", str(nested), str(claims)],
                                  capture_output=True, text=True)
            if made.returncode:
                raise ValueError("could not create nested junction fixture: " + made.stderr)
            held({}, "nested junction")
            nested.rmdir()
            case_report = run({"capture_roots": [str(claims).swapcase()], "snapshot": str(snapshot).swapcase(),
                               "archive_roots": [str(root).swapcase()], "select": False})
            if case_report["status"] != "complete":
                raise ValueError("Windows case-insensitive paths were rejected: " + case_report["reason"])
            share_script = ("import ctypes,sys; k=ctypes.WinDLL('kernel32',use_last_error=True); "
                            "k.CreateFileW.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p]; "
                            "k.CreateFileW.restype=ctypes.c_void_p; k.CloseHandle.argtypes=[ctypes.c_void_p]; "
                            "h=k.CreateFileW(sys.argv[1],0x80000000,0,None,3,0x80,None); "
                            "assert h != ctypes.c_void_p(-1).value; print('locked',flush=True); "
                            "sys.stdin.read(); k.CloseHandle(h)")
            owner = subprocess.Popen([sys.executable, "-B", "-c", share_script, str(snapshot)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                if owner.stdout.readline().strip() != "locked":
                    raise ValueError("failed to create Windows sharing conflict: " + owner.stderr.read())
                held({}, "Windows sharing conflict")
            finally:
                owner.communicate("release", timeout=10)
        history_case = retry / "ConfiguredCase.json"
        original_case = history_case.read_bytes()
        original_times = history_case.stat()
        try:
            held({"change_history_during_read": str(history_case)}, "same-size restored-mtime history rewrite")
        finally:
            history_case.write_bytes(original_case)
            os.utime(history_case, ns=(original_times.st_atime_ns, original_times.st_mtime_ns))
        held({"snapshot_sha256": "0" * 64}, "stale snapshot")
        bad_claim = dict(admission, normalized=retry_case["selection"]["case"], folder="unused")
        claim_path.write_text(json.dumps(bad_claim), encoding="utf-8")
        if "cases disagree" not in held({}, "inconsistent claim"):
            raise ValueError("inconsistent capture identities were not held")
        claim_path.write_text(json.dumps(dict(admission, folder="unused")), encoding="utf-8")
        original_snapshot = snapshot.read_bytes()
        snapshot.write_text('{"status":"new snapshot"}\n', encoding="utf-8")
        if "stale" not in held({"snapshot_sha256": Pin(snapshot)}, "stale baseline"):
            raise ValueError("baseline was not checked against the current snapshot")
        snapshot.write_bytes(original_snapshot)
        held({"baseline": "0" * 64}, "missing baseline")
        new_worker = work / "NewWorker.sqlite3"
        new_baseline = Store(new_worker, snapshot, root, tokens)
        with closing(sqlite3.connect(new_worker)) as connection:
            connection.execute("insert into exposure values (?, ?, ?)", ("new-worker", "case:" + "d" * 64, "training"))
            connection.commit()
        if "training worker" not in held({"store": str(new_worker), "baseline": new_baseline}, "new training worker"):
            raise ValueError("new training worker was not held")
        held({"capture_roots": [str(work / "missing")]}, "missing history")
        bad = work / "Truncated.sqlite3"
        bad.write_bytes(db.read_bytes()[:128])
        held({"store": str(bad)}, "truncated database")
        wrong = work / "Wrong.sqlite3"
        with closing(sqlite3.connect(wrong)) as connection:
            connection.execute("create table exposure (token text)")
        held({"store": str(wrong)}, "wrong schema")
        lockscript = "import sqlite3,sys; c=sqlite3.connect(sys.argv[1],isolation_level=None); c.execute('begin exclusive'); print('locked',flush=True); sys.stdin.read(); c.execute('rollback')"
        damaged = claim / ("b" * 64 + ".json")
        damaged.write_text("{", encoding="utf-8")
        held({}, "unreadable claim")
        damaged.unlink()
        unrelated_report = root / "Report.json"
        unrelated_report.write_text(json.dumps(dict(case=rejected_case["selection"]["case"],
                                                     native_rejection="unrelated fixture")), encoding="utf-8")
        orphan = root / "unattributed.SLDPRT"
        orphan.write_bytes(b"partial")
        if "lacks an attributable case" not in held({}, "unattributed archive"):
            raise ValueError("unattributed archive was not identified")
        orphan.unlink()
        unrelated_report.unlink()
        locked = subprocess.Popen([sys.executable, "-B", "-c", lockscript, str(db)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            if locked.stdout.readline().strip() != "locked":
                raise ValueError("failed to start real SQLite lock")
            if "writer" not in held({}, "locked store"):
                raise ValueError("lock was not detected")
        finally:
            locked.communicate("release", timeout=10)
        # SQLite permits readers alongside a RESERVED or uncommitted WAL writer.
        for mode, write in (("delete", False), ("wal", False), ("wal", True)):
            script = ("import sqlite3,sys; c=sqlite3.connect(sys.argv[1],isolation_level=None); "
                      "c.execute('pragma journal_mode=" + mode + "'); c.execute('begin immediate'); "
                      + ("c.execute(\"insert into exposure values ('pending','case:' || ?, 'training')\",('e'*64,)); " if write else "")
                      + "print('locked',flush=True); sys.stdin.read(); c.execute('rollback'); c.close()")
            writer = subprocess.Popen([sys.executable, "-B", "-c", script, str(db)], stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                if writer.stdout.readline().strip() != "locked":
                    raise ValueError("failed to start " + mode + " writer: " + writer.stderr.read())
                held({}, mode + " writer")
            finally:
                writer.communicate("release", timeout=10)
        # Keep an idle WAL connection open while a different process commits during the reader transaction.
        walholder_script = "import sqlite3,sys; c=sqlite3.connect(sys.argv[1],isolation_level=None); c.execute('pragma journal_mode=wal'); c.execute('begin'); c.execute('select count(*) from exposure').fetchone(); c.execute('commit'); print('ready',flush=True); sys.stdin.read(); c.close()"
        holder = subprocess.Popen([sys.executable, "-B", "-c", walholder_script, str(db)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            if holder.stdout.readline().strip() != "ready":
                raise ValueError("failed to start WAL store")
            wal_before = Pin(Path(str(db) + "-wal"))
            if "changed" not in held({"change_during_read": True}, "concurrent database change"):
                raise ValueError("concurrent update was not detected")
            if Pin(Path(str(db) + "-wal")) == wal_before:
                raise ValueError("concurrent writer did not change the WAL")
        finally:
            holder.communicate("release", timeout=10)
        if run_dir:
            def rank(name, extra):
                target = work / name
                command = [sys.executable, "-B", str(HERE / "RankGaps.py"), "--run", str(run_dir),
                           "--output", str(target), *extra]
                result = subprocess.run(command, capture_output=True, text=True, timeout=900)
                if result.returncode not in (0, 3):
                    raise ValueError("rank command failed: " + result.stderr)
                return json.loads((target / "Selection.json").read_bytes())
            options = ["--exposure-store", str(db), "--exposure-baseline", baseline,
                       "--exposure-snapshot", str(snapshot), "--exposure-snapshot-sha256", Pin(snapshot),
                       "--claim-root", str(claims), "--archive-root", str(root), "--reserved", str(prior)]
            checked = rank("Checked", options)
            selected_tokens = {t for c in Cases(checked).values() for t in c["tokens"]}
            if checked["exposure"]["status"] != "complete" or selected_tokens & prior_tokens:
                raise ValueError("rank command failed to exclude exposure history")
            broken = options.copy()
            broken[broken.index("--exposure-baseline") + 1] = "0" * 64
            refused = rank("Held", broken)
            if refused["exposure"]["status"] != "held" or Cases(refused) or any(
                    d["decision"] == "executable" for d in refused["decisions"]):
                raise ValueError("rank command emitted a capture decision on incomplete history")
            unsupplied = rank("Unsupplied", [])
            if Cases(unsupplied) or any(d["decision"] == "executable" for d in unsupplied["decisions"]):
                raise ValueError("rank command proposed cases without exposure history")
            unchecked = rank("Unchecked", ["--exposure-unchecked"])
            if (unchecked["exposure"]["status"] != "not_checked" or not any(
                    d["decision"] == "executable" for d in unchecked["decisions"]) or not any(
                    d["decision"] == "exposure_held" and d.get("exposure_reason") == refused["exposure"]["reason"]
                    for d in refused["decisions"])):
                raise ValueError("rank fixture did not exercise an executable exposure hold")
            if [d for d in unchecked["decisions"] if d["decision"] not in ("executable", "exposure_held")] != [
                    d for d in refused["decisions"] if d["decision"] != "exposure_held"]:
                raise ValueError("offline decisions changed on exposure hold")
        print(json.dumps(dict(status="passed", consumed_probe_and_holdout="skipped", next_candidates="selected",
                              nested_retry="skipped", retired_claim="skipped", rejected_case="skipped", prior_selection="read",
                              stale_missing_truncated_schema_locked_changed="held", original_database_unchanged=True,
                              rollback_reserved_and_wal_uncommitted="held", restored_mtime_rewrite="held",
                              cli_integration=bool(run_dir), native_calls=0)))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--child")
    parser.add_argument("--ranking", type=Path, help="fresh Ranking.json from RankGaps.py")
    parser.add_argument("--selection", type=Path, help="its Selection.json")
    parser.add_argument("--run", type=Path, help="finished run without reserved inputs for CLI integration")
    args = parser.parse_args()
    if args.child:
        Child(args.child)
    else:
        Main(args.ranking, args.selection, args.run)
