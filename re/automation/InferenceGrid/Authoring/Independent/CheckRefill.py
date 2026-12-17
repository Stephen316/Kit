# SPDX-License-Identifier: MIT
from argparse import ArgumentParser
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys


# repeated real command invocations verify replay and finite exhaustion without a vendor session
def CheckRefill(args):
    script = Path(__file__).with_name("RunRefill.py")
    original = {p: sha256(p.read_bytes()).hexdigest()
                for p in (args.supervisor, args.supervisor.parent / "Status.json", args.store, *args.reserved)}
    base = [sys.executable, "-B", str(script), "--supervisor", str(args.supervisor),
            "--store", str(args.store), "--baseline", args.baseline]
    for path in args.reserved:
        base.extend(["--reserved", str(path)])
    for slot in args.slot:
        base.extend(["--slot", slot])
    args.output.mkdir(parents=True, exist_ok=False)
    reserved, first, tokens, rounds = [], None, set(), []
    for index in range(9):
        output = args.output / str(index)
        command = [*base, "--output", str(output)]
        for path in reserved:
            command.extend(["--reserved", str(path)])
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
        if result.returncode not in (0, 3):
            raise ValueError(result.stderr)
        path = output / "Selection.json"
        report = json.loads(path.read_bytes())
        if args.slot and set(report["assigned"]).union(report["held"]).difference(args.slot):
            raise ValueError("unrequested rule received follow-up")
        candidates = [c for b in report["batches"].values() for c in b.values()]
        current = {t for c in candidates for t in c["tokens"]}
        prior = {t for p in args.reserved for b in json.loads(p.read_bytes())["batches"].values()
                 for c in b.values() for t in c["tokens"]}
        if current.intersection(prior):
            raise ValueError("selection overlaps prior reserved cases")
        if args.numeric_boundary and candidates:
            values = [10.754728078500001]
            for candidate in candidates:
                case = candidate["selection"]["case"]
                values.extend(case["parameters"].values())
                values.extend(e["value"] for e in case["options"]["program"]["edits"])
            controls = output / "Controls.json"
            controls.write_text(json.dumps(values), encoding="utf-8")
            boundary = subprocess.run(["powershell.exe", "-NoProfile", "-File",
                                      str(Path(__file__).with_name("CheckNumericBoundary.ps1")),
                                      "-InputPath", str(controls.resolve())],
                                     capture_output=True, text=True, timeout=30, check=True)
            numbers = json.loads(boundary.stdout)
            if numbers[0] == values[0] or numbers[1:] != values[1:]:
                raise ValueError("native numeric boundary changed a selected control or missed the regression")
            (output / "NativeControls.json").write_text(boundary.stdout, encoding="utf-8")
        if tokens.intersection(current) or report["capture_authorized"] or report["native_acceptance"] != "not_established":
            raise ValueError("repeat case or false capture or acceptance claim")
        with closing(sqlite3.connect(args.store.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            exposed = {r[0] for r in db.execute("SELECT DISTINCT token FROM exposure")}
        if current.intersection(exposed):
            raise ValueError("selection overlaps frozen exposure")
        for slot, assignment in report["assigned"].items():
            if len(assignment["identities"]) != 2 or slot in report["held"]:
                raise ValueError("partial independent rule assignment")
        rounds.append(dict(cases=len(candidates), assigned=sorted(report["assigned"]), held=report["held"]))
        if first is None:
            first = report
            repeated = args.output / "Repeated"
            replay = subprocess.run([*base, "--output", str(repeated)], capture_output=True, text=True, timeout=180)
            if replay.returncode != result.returncode or (repeated / "Selection.json").read_bytes() != path.read_bytes():
                raise ValueError("fresh process selection changed")
        if not candidates:
            if result.returncode != 3:
                raise ValueError("exhaustion did not hold")
            break
        tokens.update(current)
        reserved.append(path)
    else:
        raise ValueError("fixed pool did not exhaust")
    before = (args.output / "0/Selection.json").read_bytes()
    refused = subprocess.run([*base, "--output", str(args.output / "0")], capture_output=True, text=True, timeout=180)
    if refused.returncode != 1 or (args.output / "0/Selection.json").read_bytes() != before:
        raise ValueError("existing selection was changed")
    bad = subprocess.run([*base, "--baseline", "unknown", "--output", str(args.output / "Unknown")],
                         capture_output=True, text=True, timeout=180)
    if bad.returncode != 1 or (args.output / "Unknown").exists():
        raise ValueError("unknown baseline was accepted")
    unknown_slot = subprocess.run([*base, "--slot", "unknown", "--output", str(args.output / "UnknownSlot")],
                                  capture_output=True, text=True, timeout=180)
    if unknown_slot.returncode != 1 or (args.output / "UnknownSlot").exists():
        raise ValueError("unknown slot was accepted")
    failed_store = args.output / "Failed.sqlite3"
    with closing(sqlite3.connect(args.store.resolve().as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(failed_store)) as target:
            source.backup(target)
            slot = next(iter(first["assigned"]))
            target.execute("INSERT OR REPLACE INTO refused VALUES (?, ?, ?)", (args.baseline, slot, "verification refusal"))
            target.commit()
    failed = args.output / "Failed"
    result = subprocess.run([*base, "--store", str(failed_store), "--output", str(failed)],
                            capture_output=True, text=True, timeout=180)
    if result.returncode not in (0, 3):
        raise ValueError(result.stderr)
    failed_report = json.loads((failed / "Selection.json").read_bytes())
    if slot in failed_report["assigned"] or "failed independent" not in failed_report["held"][slot]:
        raise ValueError("failed rule was replenished")
    if any(sha256(p.read_bytes()).hexdigest() != pin for p, pin in original.items()):
        raise ValueError("live guard or exposure store changed")
    summary = dict(baseline=args.baseline, rounds=rounds, repeat_identical=True,
                   refused_existing_output=True, refused_unknown_baseline=True,
                   refused_unknown_slot=True, requested_slots=sorted(set(args.slot)),
                   reserved_selections=len(args.reserved), numeric_boundary=args.numeric_boundary,
                   failed_rule_held=slot, live_inputs_unchanged=True,
                   native_calls=0, native_acceptance="not_established",
                   selector_inputs=first["selector_inputs"],
                   first_selection_sha256=sha256(before).hexdigest())
    (args.output / "Verification.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("--supervisor", type=Path, required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--slot", action="append", default=[])
    parser.add_argument("--reserved", type=Path, action="append", default=[])
    parser.add_argument("--numeric-boundary", action="store_true")
    CheckRefill(parser.parse_args())
