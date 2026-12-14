import subprocess
import sys
from shutil import copytree
from threading import Event
from time import monotonic, sleep
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]
from Investigator.Storage import read, record, digest, git
from Investigator.Evidence import Evidence
from Investigator.RepairIntake import load_requests
from GapRepair.EvidenceRequests import export_requests
from GapRepair.Groups import public_finding
from GapRepair.Run import process
from CatalogueReplay import completed_result, json_bytes, sha256
from Artifacts import Artifacts
from GapRepair.CatalogueBinding import bind_catalogue
from Records import digest as record_digest
from EncoderRoundTrip.BackgroundRepairs import BackgroundRepairs


def capture(work, grouped):
    args = [sys.executable, str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"), str(work), "fresh_process"]
    if grouped:
        args.append("--grouped")
    subprocess.run(args, capture_output=True, check=True, timeout=120)
    report = read(work / "CatalogueResult.json")
    store = Artifacts(work / "Store", create=False)
    samples = {}
    for identity, sample in report["samples"].items():
        job = next(row for row in sample["jobs"] if row["kind"].startswith("capture."))
        _, records = completed_result(store, job)
        samples[identity] = {"feature": "family:extrude:boss-base-extrude", "case": records["case"]}
    record(work / "AuthoringPlan.json", {"inputs_sha256": report["plan_sha256"], "samples": samples,
                                         "source_revision": git(ROOT, "rev-parse", "HEAD")})
    return {"report": str(work / "CatalogueResult.json"), "store": str(work / "Store"),
            "sha256": digest((work / "CatalogueResult.json").read_bytes()), "plan_sha256": digest((work / "AuthoringPlan.json").read_bytes())}


def exercise(work):
    work.mkdir(parents=True)
    old, new = capture(work / "Old", False), capture(work / "New", True)
    programme = work / "Programme"
    copytree(work / "New", programme / "Catalogue")
    plan = read(programme / "Catalogue/AuthoringPlan.json")
    record(programme / "ProgrammeCataloguePlan.json", {"schema": 1, "source_revision": plan["source_revision"], "source_root": str(ROOT)})
    record(programme / "Catalogue/AuthoringRun.json", {"plan_sha256": record_digest(plan)})
    chunk = programme / "CatalogueChunk000001.json"
    chunk.write_bytes(Path(new["report"]).read_bytes())
    record(programme / "CatalogueChunk000001Receipt.json", {"plan_sha256": digest((programme / "ProgrammeCataloguePlan.json").read_bytes()),
        "catalogue_result": chunk.name, "catalogue_result_sha256": digest(chunk.read_bytes())})
    new = bind_catalogue(chunk, programme / "Catalogue/Store")
    feature = "family:extrude:boss-base-extrude"
    groups = []
    for index, descriptor in enumerate((old, new)):
        evidence = Evidence([descriptor], work / ("Replay" + str(index)))
        evidence.failures(feature)
        groups.append({value[0]: value[1] for value in evidence.groups.values()})
    key = next(key for key, group in groups[0].items() if group["rule"]["field"] and key in groups[1]
               and len(groups[1][key]["cases"]) > len(group["cases"]))
    profile = {"image": "sha256:" + "a" * 64, "modules": ["src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"],
               "guidance": "supplemental native corpus process fixture", "max_calls": 1}
    profile_path = work / "Profile.json"
    record(profile_path, profile)
    shared = work / "Shared"
    base = git(ROOT, "rev-parse", "HEAD")
    scope = shared / sha256(json_bytes([base, {key: value for key, value in profile.items() if key != "max_calls"}]))
    folder = scope / key
    record(folder / "Group.json", groups[0][key])
    record(folder / "Request.json", {"rule": key, "catalogue_sha256": old["sha256"],
                                    "finding": public_finding(groups[0][key]["rule"], groups[0][key]["cases"])})
    record(folder / "Proposal.json", {"status": "needs_evidence"})
    export_requests(scope, profile_path, Path(old["report"]), Path(old["store"]), scope / "EvidenceRequests.json")
    custody = {str(path): digest(path.read_bytes()) for path in folder.glob("*.json")}
    first = process(ROOT, Path(new["report"]), new["sha256"], profile, shared, base, lambda: False, store=Path(new["store"]))
    binding = first["supplemental_evidence_requests"][0]
    descriptor = {name: binding[name] for name in ("manifest", "sha256")}
    intake = load_requests(descriptor)
    if len(intake["pending"]) != 1 or intake["catalogue"]["sha256"] != new["sha256"]:
        raise RuntimeError("later same-rule corpus lost its distinct evidence intake")
    second = process(ROOT, Path(new["report"]), new["sha256"], profile, shared, base, lambda: False, store=Path(new["store"]))
    if first["supplemental_evidence_requests"] != second["supplemental_evidence_requests"]:
        raise RuntimeError("unchanged supplemental replay duplicated its intake")
    if len(list(shared.rglob("Request.json"))) != 1 or not all(digest(Path(path).read_bytes()) == pin for path, pin in custody.items()):
        raise RuntimeError("new evidence altered original proposal custody or charged a source-only call")
    late_publication(work, old, new, profile, base, key, groups[0][key], folder)
    record(work / "Proof.json", {"status": "passed", "real_corpus_comparison": True,
        "new_native_case_in_same_rule": True, "supplemental_intake_validated": True,
        "authenticated_sealed_programme_chunk": True,
        "late_intake_publication_unblocks_supplement": True,
        "unchanged_replay_reuses_intake": True, "prior_charge_and_proposal_preserved": True,
        "new_provider_calls": 0, "native_acceptance": "not_established"})


def late_publication(work, old, new, profile, base, key, old_group, original_folder):
    directory = work / "LateProgramme"
    copytree(work / "Programme/Catalogue", directory / "Catalogue")
    richer = read(Path(new["report"]))
    partial = {**richer, "samples": {identity: sample for identity, sample in richer["samples"].items()
                                     if identity not in read(Path(old["report"]))["samples"]}}
    chunks = [directory / "CatalogueChunk000001.json", directory / "CatalogueChunk000002.json"]
    record(chunks[0], partial)
    record(chunks[1], richer)
    late_profile = {**profile, "max_calls": 100}
    plan = {"schema": 1, "source_revision": base, "source_root": str(ROOT), "codex_repair": late_profile}
    record(directory / "ProgrammeCataloguePlan.json", plan)
    plan_hash = digest((directory / "ProgrammeCataloguePlan.json").read_bytes())
    receipts = []
    for index, chunk in enumerate(chunks, 1):
        receipt = {"plan_sha256": plan_hash, "catalogue_result": chunk.name,
                   "catalogue_result_sha256": digest(chunk.read_bytes()), "chunk": index}
        record(chunk.with_name(chunk.stem + "Receipt.json"), receipt)
        receipts.append(receipt)
    partial_binding = bind_catalogue(chunks[0], directory / "Catalogue/Store")
    evidence_a = Evidence([old], work / "LateEvidenceA")
    evidence_b = Evidence([partial_binding], work / "LateEvidenceB")
    feature = "family:extrude:boss-base-extrude"
    evidence_a.failures(feature)
    evidence_b.failures(feature)
    rules_a = {row[0]: row[1] for row in evidence_a.groups.values() if row[1]["rule"]["field"] or row[1]["rule"]["reason"] == "reader_refusal"}
    rules_b = {row[0]: row[1] for row in evidence_b.groups.values()}
    delayed_rule = next(iter(set(rules_a) & set(rules_b)))
    shared = work / "LateShared"
    scope = shared / sha256(json_bytes([base, {name: value for name, value in late_profile.items() if name != "max_calls"}]))
    for semantic, group in rules_a.items():
        owner = partial_binding if semantic == delayed_rule else old
        group = rules_b[semantic] if semantic == delayed_rule else group
        folder = scope / semantic
        record(folder / "Group.json", group)
        record(folder / "Request.json", {"rule": semantic, "catalogue_sha256": owner["sha256"],
            "finding": public_finding(group["rule"], group["cases"])})
        record(folder / "Proposal.json", {"status": "needs_evidence"})
    prior = {str(path): digest(path.read_bytes()) for path in shared.rglob("Request.json")}
    context = {"source": {"path": old["report"], "sha256": old["sha256"]}, "state": str(shared)}
    repairs = BackgroundRepairs(ROOT, directory, plan, plan_hash, context)
    original_run = repairs.run_entry
    first_gate, second_gate = Event(), Event()
    def delayed(entry):
        gate = first_gate if entry["seed"] else second_gate if Path(entry["source"]) == chunks[0] else None
        if gate is not None and not gate.wait(90):
            raise RuntimeError("staggered original-intake publisher was not released")
        return original_run(entry)
    repairs.run_entry = delayed
    def await_result(predicate):
        deadline = monotonic() + 60
        while True:
            if any(predicate(read(path)) for path in repairs.queue.glob("*.Result.json")):
                return
            if monotonic() >= deadline:
                raise RuntimeError("supplement dependency did not reach its expected real process boundary")
            sleep(0.05)
    try:
        repairs.submit(receipts[1])
        repairs.submit({"catalogue_result_sha256": old["sha256"]}, seed=True)
        repairs.submit(receipts[0])
        await_result(lambda value: value.get("supplemental_blocker"))
        first_gate.set()
        await_result(lambda value: value.get("supplemental_evidence_requests") and value.get("missing_supplemental_rules") == [delayed_rule])
        if not repairs.status()["repair_blocked"]:
            raise RuntimeError("partial supplemental coverage was treated as complete")
    finally:
        first_gate.set()
        second_gate.set()
        final = repairs.close()
    if final["repair_blocked"]:
        raise RuntimeError("superseded dependency blockers still blocked the aggregate queue")
    complete = [read(path) for path in repairs.queue.glob("*.Result.json")
                if read(path).get("supplemental_evidence_requests") and not read(path).get("missing_supplemental_rules")]
    if not complete or not any(len(row["supplemental_evidence_requests"]) >= 2 for row in complete):
        raise RuntimeError("staggered originals did not hand off every requested semantic rule")
    resumed = BackgroundRepairs(ROOT, directory, plan, plan_hash, context)
    resumed.submit(receipts[1])
    if resumed.close()["repair_blocked"]:
        raise RuntimeError("unchanged resumed queue resurrected a superseded blocker")
    if len(list(shared.rglob("Request.json"))) != len(prior) or not all(digest(Path(path).read_bytes()) == pin for path, pin in prior.items()):
        raise RuntimeError("staggered supplement publication changed prior charges or duplicated a provider reservation")


if __name__ == "__main__":
    exercise(Path(sys.argv[1]))
