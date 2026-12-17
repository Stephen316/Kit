# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import sys
import argparse
import json
import sqlite3
from contextlib import closing, ExitStack
from concurrent.futures import ProcessPoolExecutor
from itertools import batched
import DimensionPass
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile

from ResearchRules import Tangent, Clean, Index, Load, ReadBytes, Require, ROOT, digest
from ReplayRetained import Candidates, SourceKey
from RetainedCycle import Pin, Publish
from OperationFields import Retained, Verify
import CompileLengths
import ExtendFields
import LearnSwitches


def Operations(settings, guard, pins, sdk):
    spec = settings["workers"]["operations"]
    raw = ReadBytes(guard / spec["config"])
    Require(sha256(raw).hexdigest() == spec["config_sha256"], "field configuration changed")
    config = json.loads(raw)
    report = Load(Path(spec["progress"]))
    epoch = digest(dict(pins=config["pins"], sources=pins))
    folder = Path(config["output"]) / epoch
    Require(report["status"] == "drained" and report["snapshot"] == settings["snapshot"]
            and report["pins"] == config["pins"] and report["epoch"] == epoch
            and config["pins"]["runner"] == spec["revision"] and config["pins"]["reader"] == sdk
            and folder.resolve(strict=True) == Path(spec["receipts"]).resolve(strict=True), "stale field cycle")
    plans = {}
    for key, plan in Load(folder / "Active.json").items():
        Require(Path(key).name == key and plan["pins"] == config["pins"] and plan["recipe"] == key
                and plan == Load(folder / (key + ".json"))["plan"]
                and key not in report["held"] and report["rules"][key]["bindings"] == plan["bindings"],
                "withdrawn operation")
        plans[key] = dict(plan=plan)
    for worker, key in (("repair", "fillet-constant"), ("draft", "draft-neutral")):
        repair = settings["workers"][worker]
        path = Path(repair["progress"])
        proof = Load(path)
        if proof["status"] != "active":
            continue
        plan = proof["plan"]
        Require(path.resolve(strict=True).parent.parent == folder.resolve(strict=True)
                and proof["repair"] == repair["revision"] and proof["rule"] == digest(plan)
                and plan["recipe"] == key and plan["pins"] == config["pins"]
                and plan == Load(folder / (key + ".json"))["plan"] and key not in plans
                and proof["matched"] > 0 and proof["mirror_deltas"], "invalid operation repair")
        plans[key] = dict(plan=plan, repair=worker, copies=proof["mirror_deltas"])
    return plans


def Operation(rule, row):
    repair = rule.get("repair")
    results = Verify(rule["plan"], Retained(row, repair=repair == "repair"))
    if repair:
        field, = rule["plan"]["bindings"]
        values = [sample["fields"][field] for sample in results]
        Require(len({x["value"] for x in values}) > 1, "missing edited control")
        for value in values:
            if repair == "draft":
                Require(rule["copies"] == [0] and value.get("mirror_delta", 538) == 538, "draft spacing")
            else:
                Require(set(rule["copies"]) <= set(value["mirror_deltas"]), "fillet copies")
    return results


def Decode(worker, rule, row):
    if worker == "typed-offset":
        from TypedOffset import Decode as DecodeOffset
        return DecodeOffset(row)
    if worker == "mirror":
        from InferenceGrid.Authoring.Mirror.VerifyRetained import Observe
        return [dict(source=sample["source"], checkpoint=sample["checkpoint"], fields=sample["decoded"])
                for sample in Retained(row, observer=Observe)]
    if worker == "operation":
        return Operation(rule, row)
    if worker == "precision":
        return Verify(rule["plan"], Retained(row, rule["spacing"]))
    if worker == "collision":
        results = Verify(rule["plan"], Retained(row))
        Require(all(not field.get("paired") or field["mirror_delta"] == rule["delta"]
                    for result in results for field in result["fields"].values()), "angle ownership changed")
        return results
    if worker == "switches":
        samples = Retained(row, observer=LearnSwitches.Observe)
        results = LearnSwitches.VerifyTrial(rule, samples)
        for result, sample in zip(results, samples, strict=True):
            result["checkpoint"] = sample["checkpoint"]
        return results
    if worker == "dimensions":
        return Retained(row, observer=DimensionPass.Compare)
    if worker == "resolved":
        results = []
        for sample in Retained(row, observer=CompileLengths.Observe):
            fields = sample["fields"]
            repaired = CompileLengths.Apply(rule, fields, sample["build"], measured=True)
            for name, scalar in fields.items():
                if name not in repaired:
                    Require(not scalar["unresolved"], "unresolved driving length")
                    repaired[name] = dict(value=scalar["value"], unit="m", offset=scalar["offset"],
                                          kind=scalar["kind"])
            results.append(dict(source=sample["source"], checkpoint=sample["checkpoint"], fields=repaired))
        return results
    Require(worker in ("learning", "diameter"), "unknown worker")
    return ExtendFields.Check(rule, row)


def Start(reader):
    from InferenceGrid.Authoring.Mirror.VerifyRetained import Audit
    sys.addaudithook(Audit)
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "unexpected reader")


def Compare(task):
    key, worker, rule, row = task
    identity = dict(key=key, source=list(SourceKey(row)), rule=digest(rule))
    try:
        results = Decode(worker, rule, row)
        Require(results and all(r["fields"] for r in results), "empty projection")
        record = dict(identity, status="compared", results=results)
    except (BadZipFile, KeyError, ValueError, TypeError, RuntimeError, OSError) as exc:
        record = dict(identity, status="held", reason=str(exc)[:240])
    return digest(identity), record


def Prepare(config, typed_offset=None):
    revision = Pin(ROOT)
    Clean(ROOT, revision)
    settings = Load(config)
    guard = config.parent
    index = Path(settings["output"]) / "Rules.json"
    registry = Load(index)
    Require(registry == Index(settings, guard) and registry["rules"], "no current rules")
    groups, _, pins = Candidates(Load(guard / "Status.json"), None)
    recipes = defaultdict(list)
    for group in groups.values():
        for row in group:
            recipes[row[2]["case"]["recipe"]].append(row)
    plans = []
    readers = set()
    for key, item in sorted(registry["rules"].items()):
        worker = item["worker"]
        if worker == "tangent":
            spec = settings["tangent"]
            readers.add((Path(spec["reader"]).resolve(strict=True), spec["reader_revision"]))
            rule = Tangent(settings)
            Require(digest(rule) == item["rule"], "changed tangent rule")
            plans.append((key, "switches", rule, recipes["fillet-constant"]))
            continue
        spec = settings["workers"][worker]
        path = guard / spec["config"]
        raw = ReadBytes(path)
        Require(sha256(raw).hexdigest() == spec["config_sha256"], "worker configuration changed")
        args = json.loads(raw)
        readers.add((Path(args["reader"]).resolve(strict=True), args["pins"]["reader"]))
        recipe = key.removeprefix("switch/")
        entry = Load(Path(spec["receipts"]) / "Enabled.json")[recipe]
        rule = entry["candidate" if worker == "precision" else "rule"]
        Require(digest(rule) == item["rule"], "rule changed")
        plans.append((key, worker, rule, recipes[recipe]))
    (reader, sdk), = readers
    Clean(reader, sdk)
    for recipe in ("P01", "P02"):
        if recipe in recipes:
            plans.append(("dimensions/" + recipe, "dimensions", dict(reader=sdk, revision=revision), recipes[recipe]))
    operations = Operations(settings, guard, pins, sdk)
    for recipe, plan in operations.items():
        if recipe not in registry["rules"]:
            plans.append(("operation/" + recipe, "operation", plan, recipes[recipe]))
    if recipes.get("mirror-body"):
        plans.append(("operation/mirror-body", "mirror", dict(reader=sdk, revision=revision), recipes["mirror-body"]))
    unsupported = sorted(set(recipes) - {key.split("/")[-1] for key, _, _, _ in plans})
    identity = dict(revision=revision, reader=sdk, registry=digest(registry), sources=pins,
                    operations=digest(operations), unsupported=unsupported)
    if typed_offset is not None:
        typed_reader, typed_revision = typed_offset
        Clean(typed_reader, typed_revision)
        rule = dict(reader=typed_revision, revision=revision, owner="moFromEndSpec_c.f20",
                    parameter="moLengthParameter_c.f58", cache="exact_or_axial_endpoint_subtraction")
        plans.append(("typed/extrude-offset-start", "typed-offset", rule, recipes["extrude-offset-start"]))
        identity["typed_offset"] = dict(reader=typed_revision, path=str(typed_reader), rule=digest(rule))
    return identity, plans, reader, settings, registry, operations


def Tasks(plans):
    for i in range(max(len(rows) for _, _, _, rows in plans)):
        for key, worker, rule, rows in plans:
            if i < len(rows):
                yield key, worker, rule, rows[i]


def Account(record, counts, coverage):
    results = record.get("results", [])
    Require(record["status"] in ("held", "compared") and
            bool(results) == (record["status"] == "compared"), "invalid replay result")
    for bucket in (counts, coverage[record["key"]]):
        bucket["projections"] += len(results)
        bucket["fields"] += sum(len(r["fields"]) for r in results)
        bucket[record["status"]] += 1


def Restore(output, identity, plans):
    progress = output / "Progress.json"
    receipts, counts, coverage = {}, Counter(), defaultdict(Counter)
    tasks = iter(Tasks(plans))
    if progress.exists():
        saved = Load(progress)
        Require(saved["status"] in ("drained", "running") and all(saved[k] == v for k,v in identity.items()),
                "stale retained replay")
        size = saved["completed"]
        Require(type(size) is int and 0 < size <= sum(len(rows) for _,_,_,rows in plans), "invalid replay prefix")
        for _ in range(size):
            key, _, rule, row = next(tasks)
            expected = dict(key=key, source=list(SourceKey(row)), rule=digest(rule))
            path = output / (digest(expected) + ".json")
            raw = ReadBytes(path)
            record = json.loads(raw)
            Require(path.name not in receipts and all(record[k] == v for k,v in expected.items()), "wrong comparison")
            receipts[path.name] = sha256(raw).hexdigest()
            Account(record, counts, coverage)
        Require(digest(receipts) == saved["receipts"] and dict(counts) == saved["counts"]
                and coverage == saved["coverage"], "retained replay evidence changed")
    return tasks, receipts, counts, coverage


def Run(config, output, resume=False, typed_offset=None, typed_only=False):
    output.mkdir(exist_ok=resume)
    Require(output.resolve() == output.absolute(), "redirected replay directory")
    with closing(sqlite3.connect(output / "Owner.sqlite3", timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        return Execute(config, output, typed_offset, typed_only)


def Execute(config, output, typed_offset=None, typed_only=False):
    identity, plans, reader, settings, registry, operations = Prepare(config, typed_offset)
    if typed_only:
        Require(typed_offset is not None, "typed-only scope requires pinned reader")
        plans = [p for p in plans if p[1] == "typed-offset"]
        identity["scope"] = "typed-offset-only"
    guard = config.parent
    index = Path(settings["output"]) / "Rules.json"
    revision, sdk, pins, unsupported = (identity[k] for k in ("revision","reader","sources","unsupported"))
    tasks, receipts, counts, coverage = Restore(output, identity, plans)
    summary = dict(**identity, native_acceptance="not_established", coverage=coverage,
                   counts=counts, status="running")
    with ExitStack() as stack:
        pool = stack.enter_context(ProcessPoolExecutor(max_workers=4, initializer=Start, initargs=(reader,)))
        typed_pool = (stack.enter_context(ProcessPoolExecutor(max_workers=1, initializer=Start,
                      initargs=(typed_offset[0],))) if typed_offset is not None else None)
        for batch in batched(tasks, 16):
            Require(not (guard / "Stop.json").exists() and Load(config) == settings
                    and Load(index) == registry == Index(settings, guard), "guard or registry changed")
            futures = [(typed_pool if task[1] == "typed-offset" else pool).submit(Compare, task)
                       for task in batch]
            for future in futures:
                token, record = future.result()
                Account(record, counts, coverage)
                path = output / (token + ".json")
                Require(path.name not in receipts, "duplicate rule and source")
                if path.exists():
                    Require(Load(path) == json.loads(json.dumps(record)), "conflicting unfinished record")
                Publish(path, record)
                receipts[path.name] = sha256(ReadBytes(path)).hexdigest()
            summary.update(completed=len(receipts), receipts=digest(receipts))
            Publish(output / "Progress.json", summary)
    Clean(ROOT, revision)
    Clean(reader, sdk)
    if typed_offset is not None:
        Clean(*typed_offset)
    Require(Load(config) == settings and Load(index) == registry == Index(settings, guard)
            and Operations(settings, guard, pins, sdk) == operations
            and Candidates(Load(guard / "Status.json"), None)[2] == pins, "evidence changed")
    Require(receipts and not (guard / "Stop.json").exists()
            and {p.name for p in output.glob("*.json") if p.name != "Progress.json"} == set(receipts),
            "unexpected replay contents or stop")
    summary.update(status="drained", completed=len(receipts), receipts=digest(receipts), missing=[key for key, _, _, rows in plans if not rows])
    Publish(output / "Progress.json", summary)
    return 3 if unsupported or counts["held"] or summary["missing"] else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--typed-offset-reader", type=Path)
    parser.add_argument("--typed-offset-revision")
    parser.add_argument("--typed-offset-only", action="store_true")
    args = parser.parse_args()
    Require(bool(args.typed_offset_reader) == bool(args.typed_offset_revision), "typed reader requires exact revision")
    typed = ((args.typed_offset_reader.resolve(strict=True), args.typed_offset_revision)
             if args.typed_offset_reader else None)
    sys.exit(Run(args.config.resolve(strict=True), args.output, args.resume, typed, args.typed_offset_only))
