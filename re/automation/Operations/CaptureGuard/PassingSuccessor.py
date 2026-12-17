import hashlib
import json
import pathlib
import sqlite3
import time


def ReadObject(run, pin):
    if (
        not isinstance(pin, str)
        or len(pin) != 64
        or any(char not in "0123456789abcdef" for char in pin)
    ):
        raise ValueError("invalid completed capture object pin")
    path = run / "Store/objects" / pin[:2] / pin
    if any(
        parent.is_symlink() or parent.is_junction() for parent in (path, *path.parents)
    ):
        raise ValueError("capture evidence traverses a redirected path")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("completed capture object changed")
    return json.loads(raw)


def CompletedRows(run):
    for attempt in range(3):
        connection = sqlite3.connect(
            (run / "Store/ledger.sqlite3").as_uri() + "?mode=ro", uri=True, timeout=3
        )
        try:
            return connection.execute(
                "SELECT id,result,definition FROM jobs WHERE kind='capture.catalogue.solidworks.batch' AND state='completed' ORDER BY id"
            ).fetchall()
        except sqlite3.OperationalError as error:
            if "locked" not in str(error).lower() or attempt == 2:
                raise
        finally:
            connection.close()
        time.sleep(0.1)


def SelectBases(bases, entries, source, *, repair_canaries=()):
    observations = {}
    reports = set()
    for entry in entries:
        run = pathlib.Path(entry["run"]).absolute()
        rows = CompletedRows(run)
        for job, result_pin, definition in rows:
            if json.loads(definition)["tool_version"] != source:
                continue
            result = ReadObject(run, result_pin)
            report_pin = result["output_artifacts"]["report"]["sha256"]
            report = ReadObject(run, report_pin)
            reports.add(report_pin)
            for case in report["cases"]:
                if case.get("verification_mode", "fresh_process") != "fresh_process":
                    continue
                canonical = json.dumps(
                    case["case"], sort_keys=True, separators=(",", ":")
                )
                identity = hashlib.sha256(canonical.encode()).hexdigest()
                value = observations.setdefault(
                    identity, dict(recipe=case["case"]["recipe"], rejected=False)
                )
                value["rejected"] |= (
                    "native_rejection" in case
                    or case.get("verification_mode", "fresh_process") != "fresh_process"
                )
    table = {}
    for observation in observations.values():
        counts = table.setdefault(observation["recipe"], dict(accepted=0, rejected=0))
        counts["rejected" if observation["rejected"] else "accepted"] += 1
    for recipe, counts in table.items():
        counts["eligible"] = (
            counts["accepted"] >= 3
            and counts["rejected"] == 0
            and recipe not in ("P05", "revolve-thin", "revolve-cut", "cut-revolve")
        )
    for recipe in repair_canaries:
        if recipe=='P05':
            continue
        table.setdefault(recipe,dict(accepted=0,rejected=0)).update(eligible=True,source_bound_repair_canary=True)
    selected = [
        sample
        for sample in bases
        if table.get(sample["case"]["recipe"], {}).get("eligible", False)
    ]
    if not selected:
        raise ValueError(
            "no source-bound measured passing successor variants; fix canary required"
        )
    return selected, dict(
        schema_version=1,
        source=source,
        variants=table,
        reports=sorted(reports),
        policy="three distinct accepted cases and zero rejections; thin and cut require separate fix-canary promotion",
    )
