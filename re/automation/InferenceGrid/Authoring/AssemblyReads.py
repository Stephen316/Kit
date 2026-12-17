# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

from OperationFields import Require
from Records import digest
from RetainedCycle import Clean, Publish, ReadBytes


def Hash(path):
    Require(path.resolve(strict=True) == path and path.is_file(), "redirected assembly evidence")
    with path.open("rb") as stream:
        result = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def Inputs(spec):
    root = Path(spec["root"]).resolve(strict=True)
    Clean(root, spec["revision"])
    Require(not subprocess.check_output(["git", "-C", root, "status", "--porcelain",
        "--untracked-files=all", "--", "src", "re/automation"]), "dirty assembly SDK")
    raw = ReadBytes(root / "re/automation/Corpus.json")
    Require(sha256(raw).hexdigest() == spec["manifest_sha256"], "changed assembly manifest")
    manifest = json.loads(raw)
    assets = {a["path"]: a for a in manifest["assets"]}
    Require(len(assets) == len(manifest["assets"]), "duplicate manifest source")
    roster = sorted(k for k,a in assets.items() if a.get("format") == "sldasm" and a["kind"] == "native")
    selected = spec.get("assets", roster)
    Require(isinstance(selected, list) and selected and len(selected) == len(set(selected))
            and set(selected) <= set(roster), "unknown or duplicate assembly source")
    return root, manifest["source_revision"], assets, selected


def Inspect(folder, spec, source, inputs):
    root, revision, assets, _ = inputs
    Require(folder.resolve(strict=True) == folder, "redirected assembly directory")
    path = folder / "receipt.json"
    receipt_hash = Hash(path)
    r = json.loads(ReadBytes(path, 256 * 1024 * 1024))
    Require(r["manifest_sha256"] == spec["manifest_sha256"] and r["corpus_revision"] == revision
            and r["sdk_revision"] == spec["revision"] and r["source"] == assets[source]
            and r["component_resolution"] == "pinned_components" and r["options"]["strict"] is True
            and r["native_acceptance"] == "not_established" and r["portable_complete"] is False
            and r["semantic_qualification"] == "unverified", "assembly evidence identity changed")
    Require(r["tool_sources"]["SolidworksReader.py"] == Hash(root/"re/automation/SolidworksReader.py"),
            "assembly reader changed")
    Require(all(assets[a["path"]] == a for a in r["assembly_sources"]), "changed sibling manifest")
    for link in r["linked_sources"]:
        child = link["source"]
        Require(child["sha256"] == assets[child["path"]]["sha256"], "unbound assembly component")
    document = Hash(folder/"document.json")
    Require(document == r["neutral_sha256"] and receipt_hash == Hash(path), "assembly document or receipt changed")
    return dict(document=document, receipt=receipt_hash, source=source, counts=r["assembly_counts"],
                unresolved=r["counts"]["unresolved"], portable_complete=False, native_acceptance="not_established")


def Advance(label, spec, source, inputs, output, children, attempts, finished):
    root = inputs[0]
    token = digest(dict(root=str(root), revision=spec['revision'], manifest=spec['manifest_sha256'], source=source))
    target = output / ("Assembly-" + token)
    marker = output / ("Verified-" + token + ".json")
    first_stage = output / ("CheckingAssembly-" + token + "-1")
    if target.exists() and not marker.exists():
        Require(attempts.get(label) == token + "-2", "unowned assembly publication")
        prior = Inspect(first_stage, spec, source, inputs)
        Require(prior == Inspect(target, spec, source, inputs), "interrupted assembly reads disagree")
        Publish(marker, dict(token=token, result=prior))
    if marker.exists():
        proof = json.loads(ReadBytes(marker))
        Require(proof["token"] == token and proof["result"] == Inspect(target, spec, source, inputs),
                "completed assembly evidence changed")
        Require(Inspect(first_stage, spec, source, inputs) == proof["result"], "assembly first read changed")
        if attempts.get(label) == token + "-2":
            attempts.pop(label)
            Publish(output/"Attempts.json", attempts)
        counts = proof["result"]["counts"]
        return dict(state="research", source=source, detail=str(target/"document.json"),
                    summary=f"{counts['documents']} linked documents, {counts['mates']} mates, unqualified")
    child = children.get(label)
    if child is not None:
        if child.poll() is None:
            return dict(state="running", pid=child.pid, source=source, summary="reading pinned assembly")
        del children[label]
        Require(child.returncode == 0, "assembly reader refused source, see Assembly-" + token + ".log")
    for index in (1, 2):
        stage = output / ("CheckingAssembly-" + token + "-" + str(index))
        key = token + "-" + str(index)
        if stage.exists():
            Require(attempts.get(label) == key or (index == 1 and attempts.get(label) == token + "-2"),
                    "unowned assembly output")
            result = Inspect(stage, spec, source, inputs)
            if index == 1:
                first = result
                continue
            Require(first == result, "independent assembly reads disagree")
            stage.rename(target)
            Publish(marker, dict(token=token, result=result))
            attempts.pop(label, None)
            Publish(output/"Attempts.json", attempts)
            return Advance(label, spec, source, inputs, output, children, attempts, finished)
        Require(not target.exists() and attempts.get(label) != key, "unchanged interrupted or refused assembly read")
        if any(k.startswith("assembly_read_") and v.poll() is None for k,v in children.items()):
            return dict(state="running", source=source, summary="waiting for previous assembly")
        attempts[label] = key
        Publish(output/"Attempts.json", attempts)
        with (output / ("Assembly-" + token + ".log")).open("ab") as log:
            children[label] = subprocess.Popen([sys.executable, "-B", "-m", "KitCli", "research", "--offline",
                "--root", root, "solidworks", "--asset", source, "--output", stage], cwd=root,
                stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return dict(state="starting", source=source, summary=f"assembly read {index} of 2")


def AssemblyReads(settings, workers, output, children, attempts, finished):
    spec = settings["assembly_reads"]
    for key in list(workers):
        if key.startswith("assembly_read_") or key == "assembly_inputs":
            del workers[key]
    inputs = Inputs(spec)
    for source in inputs[-1]:
        label = "assembly_read_" + sha256(source.encode()).hexdigest()
        if label in finished and finished[label]['state'] == 'held':
            workers[label] = finished[label]
            continue
        try:
            state = Advance(label, spec, source, inputs, output, children, attempts, finished)
        except (ValueError, KeyError, TypeError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
            state = dict(state="held", source=source, summary=str(exc)[:160])
        workers[label] = state
        if state["state"] in ("held", "research"):
            finished[label] = state
