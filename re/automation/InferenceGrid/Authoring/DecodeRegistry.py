# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import sys
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import batched
import DimensionPass
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile

from ResearchRules import Clean, Index, Load, ReadBytes, Require, ROOT, digest
from ReplayRetained import Candidates, SourceKey
from RetainedCycle import Pin, Publish
from OperationFields import Retained, Verify
import CompileLengths
import ExtendFields
import LearnSwitches


def Decode(worker, rule, row):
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


def Run(config, output):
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
    output.mkdir(exist_ok=False)
    counts = Counter()
    summary = dict(revision=revision, reader=sdk, registry=digest(registry), sources=pins,
                   native_acceptance="not_established", counts=counts, status="running")
    tasks = ((key, worker, rule, rows[i]) for i in range(max(len(rows) for _, _, _, rows in plans))
             for key, worker, rule, rows in plans if i < len(rows))
    with ProcessPoolExecutor(max_workers=4, initializer=Start, initargs=(reader,)) as pool:
        for batch in batched(tasks, 16):
            Require(not (guard / "Stop.json").exists() and Load(config) == settings
                    and Load(index) == registry == Index(settings, guard), "guard or registry changed")
            for token, record in pool.map(Compare, batch):
                results = record.get("results", [])
                counts["projections"] += len(results)
                counts["fields"] += sum(len(r["fields"]) for r in results)
                counts[record["status"]] += 1
                path = output / (token + ".json")
                Require(not path.exists(), "duplicate rule and source")
                Publish(path, record)
            Publish(output / "Progress.json", summary)
    Clean(ROOT, revision)
    Clean(reader, sdk)
    Require(Load(config) == settings and Load(index) == registry == Index(settings, guard)
            and Candidates(Load(guard / "Status.json"), None)[2] == pins, "evidence changed")
    summary.update(status="drained", missing=[key for key, _, _, rows in plans if not rows])
    Publish(output / "Progress.json", summary)
    return 3 if counts["held"] or summary["missing"] else 0


if __name__ == "__main__":
    sys.exit(Run(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2])))
