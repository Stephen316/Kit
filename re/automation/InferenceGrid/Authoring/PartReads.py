# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import json
import sqlite3
import subprocess
import sys

from AssemblyReads import Hash
from CycleContext import Load
from OperationFields import Require
from Records import digest
from RetainedCycle import Clean, Publish, ReadBytes, ROOT


def Inputs(spec):
    root = Path(spec["root"]).resolve(strict=True)
    Clean(root, spec["revision"])
    Require(not subprocess.check_output(["git", "-C", root, "status", "--porcelain",
        "--untracked-files=all", "--", "src", "re/automation"]), "dirty part SDK")
    raw = ReadBytes(root/"re/automation/Corpus.json")
    Require(sha256(raw).hexdigest() == spec["manifest_sha256"], "changed part manifest")
    manifest = json.loads(raw)
    parts = [a for a in manifest["assets"] if a.get("format") == "sldprt" and a["kind"] == "native"]
    roster = {a["path"]:a for a in parts}
    names = spec.get("assets", sorted(roster))
    Require(len(roster) == len(parts) and isinstance(names, list) and names
            and len(set(names)) == len(names) and set(names) <= set(roster), "invalid part selection")
    return root, manifest["source_revision"], {name:roster[name] for name in names}


def LinkedDigest(directory, asset):
    from convert.adapters.solidworks.Core.Adapter import SemanticShaTwo, KSourceSemanticShaTwoFive
    from interchange.document.Models.DocumentModel import CadDocument
    raw = ReadBytes(directory/"First"/"document.json", 64*1024*1024)
    value = json.loads(raw)
    source = value["source"]
    metadata = value["metadata"]
    Require(source["path"] == "<memory>" and source["sha256"] == asset["sha256"]
            and source["format_id"] == "solidworks.sldprt" and metadata["kit.research_read_status"]=="unqualified",
            "part identity differs from asset")
    before = dict(value, metadata={k:v for k,v in metadata.items() if k != "kit.research_read_status"})
    Require(SemanticShaTwo(CadDocument.from_json(json.dumps(before))) == metadata[KSourceSemanticShaTwoFive],
            "standalone source semantic hash changed")
    source["path"] = asset["path"]
    metadata[KSourceSemanticShaTwoFive] = SemanticShaTwo(CadDocument.from_json(json.dumps(value)))
    return sha256(json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()).hexdigest()


def Pair(directory, spec, revision, asset, sdk):
    pair = []
    for side in ("First", "Second"):
        folder = directory/side
        receipt = folder/"receipt.json"
        raw = ReadBytes(receipt, 32*1024*1024)
        r = json.loads(raw)
        Require(r["source"] == asset and r["sdk_revision"] == spec["revision"]
                and r["sdk_sources_sha256"] == sdk and r["corpus_revision"] == revision
                and r["manifest_sha256"] == spec["manifest_sha256"]
                and r["validation"] == "model_and_reconstruction_passed"
                and r["options"] == dict(configuration=None, strict=True, include_brep=True, include_tessellation=True)
                and r["native_acceptance"] == "not_established" and r["portable_complete"] is False
                and r["semantic_qualification"] == "unverified", "part receipt scope or identity changed")
        Require(Hash(folder/"document.json") == r["neutral_sha256"] and Hash(receipt) == sha256(raw).hexdigest(),
                "changed part document or receipt")
        pair.append(dict(document=r["neutral_sha256"], receipt=sha256(raw).hexdigest(),
                         counts=r["counts"], fingerprint=r["fingerprint"]))
    Require(pair[0] == pair[1], "independent part reads disagree")
    linked=LinkedDigest(directory,asset)
    Require(Hash(directory/"First"/"document.json")==pair[0]["document"],"part changed during link projection")
    return dict(pair[0],linked_sha256=linked,source_sha256=asset["sha256"])


def Frame(process):
    line = process.stdout.readline(1024*1024)
    Require(line.endswith(b"\n"), "part session closed or oversized message")
    return json.loads(line)


def Open(stack, root, spec):
    processes = []
    ready = []
    for _ in range(2):
        child = stack.enter_context(subprocess.Popen([sys.executable, "-B", root/"re/automation/SolidworksReader.py",
            "--root", root, "--session"], cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
        processes.append(child)
        ready.append(Frame(child))
    Require(all(r["status"]=="ready" and r["protocol"]==1 and r["sdk_revision"]==spec["revision"]
                and r["sdk_sources_sha256"]==ready[0]["sdk_sources_sha256"] for r in ready)
            and ready[0]["pid"] != ready[1]["pid"], "independent part sessions unavailable")
    return processes, ready


def ReadPair(processes, ready, path, source, token):
    for child, side in zip(processes, ("First", "Second"), strict=True):
        request = dict(id=token, asset_paths=[source], batch=False, output=str(path/side))
        child.stdin.write((json.dumps(request)+"\n").encode())
        child.stdin.flush()
    responses = [Frame(child) for child in processes]
    for response, identity in zip(responses, ready, strict=True):
        Require(response["id"] == token and response["pid"] == identity["pid"]
                and not response.get("fatal"), "reader session identity or source drift")
    return [r.get("error","reader refused source")[:280] for r in responses if r["status"] != "ok"]


def Guard(config, settings):
    Require(not (config.parent/"Stop.json").exists() and Load(config)==settings
            and Hash(config.parent/"Status.json")==settings["snapshot"], "part supervision changed")


def Run(config, expected):
    settings = Load(config)
    Require(digest(settings)==expected, "changed part configuration")
    Clean(ROOT, settings["revision"])
    Guard(config,settings)
    spec = settings["part_reads"]
    root, revision, roster = Inputs(spec)
    sys.path.insert(0,str(root/"src"))
    output = Path(settings["output"]).resolve(strict=True)
    index = output/"Parts.json"
    with closing(sqlite3.connect(output/"Parts.sqlite3",timeout=0)) as owner, ExitStack() as stack:
        owner.execute("BEGIN EXCLUSIVE")
        report = Load(index) if index.exists() else dict(config=expected, entries={}, total=len(roster),
            portable_complete=False, native_acceptance="not_established")
        rows = report["entries"]
        Require(report["config"]==expected and report["total"]==len(roster)
                and set(rows)<=set(roster), "different part recovery roster")
        processes = None
        report["status"]="running"
        Publish(index,report)
        for source,asset in roster.items():
            Guard(config,settings)
            token = digest(dict(asset=asset,revision=spec["revision"],manifest=spec["manifest_sha256"]))
            path = output/("Part-"+token)
            if source in rows:
                row = rows[source]
                Require(row["token"]==token and row["state"] in ("reading","held","research"), "invalid part checkpoint")
                if row["state"]=="held":
                    continue
                try:
                    result = Pair(path,spec,revision,asset,report["sdk"])
                    if row["state"]=="research":
                        Require(result==row["result"], "changed part checkpoint")
                    rows[source]=dict(state="research",token=token,result=result)
                except (OSError,ValueError,TypeError,KeyError,RuntimeError) as exc:
                    rows[source]=dict(state="held",token=token,reason=str(exc)[:280])
                Publish(index,report)
                continue
            if processes is None:
                processes,ready = Open(stack,root,spec)
                sdk = ready[0]["sdk_sources_sha256"]
                Require(report.get("sdk",sdk)==sdk, "changed part SDK")
                report["sdk"]=sdk
            try:
                path.mkdir()
            except FileExistsError:
                rows[source]=dict(state="held",token=token,reason="unowned part output")
                Publish(index,report)
                continue
            rows[source]=dict(state="reading",token=token)
            Publish(index,report)
            try:
                errors = ReadPair(processes,ready,path,source,token)
            except (OSError,ValueError,TypeError,KeyError,RuntimeError) as exc:
                rows[source]=dict(state="held",token=token,reason=f"interrupted part session: {exc}"[:280])
                Publish(index,report)
                raise
            Guard(config,settings)
            try:
                Require(not errors, " | ".join(errors))
                result=Pair(path,spec,revision,asset,report["sdk"])
                rows[source]=dict(state="research",token=token,result=result)
            except (OSError,ValueError,TypeError,KeyError,RuntimeError) as exc:
                rows[source]=dict(state="held",token=token,reason=str(exc)[:280])
            Publish(index,report)
        Guard(config,settings)
        Require(Inputs(spec)==(root,revision,roster), "changed part inputs")
        Clean(ROOT,settings["revision"])
        report.update(status="settled", verified=sum(row["state"]=="research" for row in rows.values()))
        Publish(index,report)


if __name__ == "__main__":
    Run(Path(sys.argv[1]).resolve(strict=True), sys.argv[2])
