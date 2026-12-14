from pathlib import Path
import os
import time

from GapRepair.Groups import public_finding
from GapRepair.Run import candidate
from Investigator.Privacy import check_public, public_source
from Investigator.RepairEvidence import consented, affirmative
from Investigator.RepairStaging import stage_candidate
from Investigator.Storage import digest, read, record, reserve, git
from Supervisor import Busy, lock


def canonical_evidence(row):
    action, result = row["action"], row["result"]
    if action["tool"] == "replay_rejection":
        return {"tool": "replay_rejection", "semantic_evidence_sha256": result["semantic_evidence_sha256"]}
    if action["tool"] == "read_source":
        return {"tool": "read_source", "arguments": action["arguments"], "result": result}
    return {key: value for key, value in row.items() if key != "controller_revision"}


def canonical_rows(rows):
    values = {digest(canonical_evidence(row)): canonical_evidence(row) for row in rows}
    return [values[key] for key in sorted(values)]


class RepairLoop:
    def __init__(self, intake, spec, sources, evidence, stop):
        self.intake, self.spec, self.sources, self.evidence, self.stop = intake, spec, sources, evidence, stop
        self.directory = Path(spec["directory"]) / "RepairEvidence"
        self.requests = {}
        self.features = {}
        if intake:
            plans = [entry["plan"] for entry in evidence.catalogues if entry["identity"] == intake["catalogue"]["sha256"]]
            if len(plans) != 1:
                raise ValueError("repair intake requires its exact retained authoring plan")
            for entry in intake["pending"]:
                handle = "repair-" + entry["request_sha256"][:24]
                self.requests[handle] = entry
                group = read(Path(entry["group"]))
                self.features[handle] = sorted({plans[0]["samples"][case]["feature"] for case in group["cases"]})

    def semantic_attempt(self, entry, rows):
        guards = sorted({row["result"]["semantic_evidence_sha256"] for row in rows
                         if row["action"]["tool"] == "replay_rejection"})
        if not guards:
            return canonical_rows(rows)
        source = {path: digest(git(self.sources.root, "show", self.spec["controller_revision"] + ":" + path).encode())
                  for path in sorted(self.intake["profile"]["modules"])}
        return {"guard_semantics": guards, "approved_source_content": source}

    def applicable(self, row):
        import re
        if not self.evidence.receipt_qualified(row["action"], row["result"]):
            return False
        if (row["action"]["tool"] in {"replay_rejection", "correlate", "stream_inventory"}
                and self.evidence.holdouts.independence_status()["status"] == "independent_evidence_blocked"):
            return False
        previous = row.get("controller_revision")
        if not isinstance(previous, str) or not re.fullmatch("[0-9a-f]{40}", previous):
            return False
        if previous != self.spec["controller_revision"]:
            git(self.sources.root, "merge-base", "--is-ancestor", previous, self.spec["controller_revision"])
            changed = git(self.sources.root, "diff", "--name-only", previous, self.spec["controller_revision"], "--",
                          "src", "Cli", "tools", "re/automation").splitlines()
            harmless = {"re/automation/Investigator/RepairLoop.py", "re/automation/Investigator/Transport.py",
                        "re/automation/Investigator/RepairSmoke.py", "re/automation/Investigator/EvidenceRepairAcceptance.json",
                        "re/automation/GapRepair/Run.py", "re/automation/CodecPromotion/Candidate.py",
                        "re/automation/Investigator/Run.py", "re/automation/Investigator/Native.py",
                        "re/automation/InferenceGrid/FeatureSpecs.py"}
            if set(changed) - harmless:
                return False
        return row.get("intake_sha256") == digest(self.intake) and affirmative(row["action"], row["result"])

    def pending(self):
        rows = []
        for handle, entry in self.requests.items():
            request = read(Path(entry["request"]))
            group = read(Path(entry["group"]))
            cases = self.evidence.discovery_cases(group, catalogue_sha256=self.intake["catalogue"]["sha256"], disclose=True)
            rows.append({"repair_id": handle, "status": "needs_evidence", "finding": self.evidence.public_projection(consented(public_finding(group["rule"], cases), self.intake["profile"].get("share_failure_evidence", False))),
                         "required_features": self.features[handle],
                         "replayed_gap_ids": [key for key, value in self.evidence.groups.items() if value[0] == request["rule"]],
                         "original_request_sha256": entry["request_sha256"]})
        acquired = []
        for path in sorted((self.directory / "Receipts").glob("*.json")):
            row = read(path)
            if digest(row) != path.stem or not self.applicable(row):
                continue
            args = row["action"]["arguments"]
            acquired.append({"id": path.stem, "tool": row["action"]["tool"],
                "arguments": args, "status": row["result"].get("status"),
                "approved_module": args.get("path") in (self.intake["profile"]["modules"] if self.intake else [])})
        return check_public({"requests": rows, "modules": self.intake["profile"]["modules"] if self.intake else [],
            "acquired_receipts": acquired[-64:], "omitted_receipts": max(0, len(acquired) - 64),
            "next": "inspect source and acquire deterministic corpus or authenticated loader evidence; then retry_repair with tool_receipt ids",
            "native_acceptance": "not_established"})

    def acquired(self, action, result):
        if not self.intake:
            return result
        result = consented(result, self.intake["profile"].get("share_failure_evidence", False))
        if not affirmative(action, result) or not self.evidence.receipt_qualified(action, result):
            return result
        value = check_public({"action": action, "result": result, "controller_revision": self.spec["controller_revision"],
                              "intake_sha256": digest(self.intake)})
        identity = digest(value)
        record(self.directory / "Receipts" / (identity + ".json"), value)
        return {**result, "tool_receipt": identity}

    def replay_rejection(self, repair_id, gap_id):
        from Investigator.GuardDiagnostics import acquire
        if repair_id not in self.requests or gap_id not in self.evidence.groups:
            raise ValueError("guard replay requires an admitted repair and replayed gap")
        entry = self.requests[repair_id]
        for name in ("request", "proposal", "group"):
            if digest(Path(entry[name]).read_bytes()) != entry[name + "_sha256"]:
                raise ValueError("original repair evidence changed")
        request = read(Path(entry["request"]))
        if self.evidence.groups[gap_id][0] != request["rule"]:
            raise ValueError("guard replay differs from the admitted semantic repair")
        if not self.intake["profile"].get("share_failure_evidence", False):
            return {"status": "failure_evidence_not_shared", "validated": False}
        excluded = {dataset["samples"][-1]["case"] for dataset in self.evidence.datasets.values()
                    if dataset.get("samples")}
        result = acquire(self.evidence, gap_id, catalogue_sha256=self.intake["catalogue"]["sha256"],
                         catalogue=self.intake["catalogue"], excluded_cases=excluded)
        if result["status"] != "guard_observed":
            return result
        receipt = read(self.evidence.directory / "Findings" / (result["evidence_id"] + ".json"))
        if (digest(receipt) != result["evidence_id"] or not receipt["repeatable"]
                or not receipt["untraced"] == receipt["traced"][0] == receipt["traced"][1]
                or receipt["catalogue_sha256"] != self.intake["catalogue"]["sha256"]):
            raise ValueError("guard replay has no unchanged authenticated decode")
        observations = result.pop("observations")
        semantic = digest({"rule": request["rule"], "observations": observations,
                           "reader_source_sha256": receipt["reader_source_sha256"]})
        bound = {"repair_id": repair_id, "gap_id": gap_id, "intake_sha256": digest(self.intake),
                 "request_sha256": entry["request_sha256"], "guard_receipt_sha256": result["evidence_id"],
                 "semantic_evidence_sha256": semantic}
        record(self.directory / "GuardBindings" / (digest(bound) + ".json"), bound)
        return {**result, "failures": {"observations": observations}, "validated": True,
                "unchanged_decoder_outcome": True, "native_verified_cases": 1,
                "semantic_evidence_sha256": semantic}

    def retry(self, repair_id, evidence_ids):
        import re
        if repair_id not in self.requests or not 2 <= len(set(evidence_ids)) <= 12:
            raise ValueError("retry requires an admitted repair and two to twelve distinct acquired receipts")
        if any(not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value) for value in evidence_ids):
            raise ValueError("invalid acquired evidence identity")
        rows = [read(self.directory / "Receipts" / (value + ".json")) for value in sorted(set(evidence_ids))]
        scope = digest([self.requests[repair_id]["request_sha256"], self.semantic_attempt(self.requests[repair_id], rows)])
        directory = Path(self.spec["shared_ledger"]) / "EvidenceRetryOwners"
        directory.mkdir(parents=True, exist_ok=True)
        while True:
            if self.stop():
                raise InterruptedError("repair paused before question ownership")
            try:
                owner = lock(directory / (scope + ".lock"))
                break
            except Busy:
                time.sleep(0.25)
        try:
            return self._retry(repair_id, evidence_ids)
        finally:
            os.close(owner)

    def _retry(self, repair_id, evidence_ids):
        if repair_id not in self.requests or not 2 <= len(set(evidence_ids)) <= 12:
            raise ValueError("retry requires an admitted repair and two to twelve distinct acquired receipts")
        entry = self.requests[repair_id]
        for name in ("request", "proposal", "group"):
            if digest(Path(entry[name]).read_bytes()) != entry[name + "_sha256"]:
                raise ValueError("original repair evidence changed")
        independence = self.evidence.holdouts.independence_status()
        if independence["status"] == "independent_evidence_blocked":
            return independence
        rows = []
        for identity in sorted(set(evidence_ids)):
            import re
            if not re.fullmatch("[0-9a-f]{64}", identity):
                raise ValueError("invalid acquired evidence identity")
            row = read(self.directory / "Receipts" / (identity + ".json"))
            if digest(row) != identity or not self.applicable(row):
                raise ValueError("acquired evidence is stale or changed")
            if not affirmative(row["action"], row["result"]):
                raise ValueError("receipt contains no affirmative acquired evidence")
            if row["action"]["tool"] == "replay_rejection":
                if row["action"]["arguments"]["repair_id"] != repair_id:
                    raise ValueError("guard receipt belongs to a different admitted repair")
                guard = row["result"]
                bound = {"repair_id": repair_id, "gap_id": row["action"]["arguments"]["gap_id"],
                         "intake_sha256": digest(self.intake), "request_sha256": entry["request_sha256"],
                         "guard_receipt_sha256": guard["evidence_id"],
                         "semantic_evidence_sha256": guard["semantic_evidence_sha256"]}
                if read(self.directory / "GuardBindings" / (digest(bound) + ".json")) != bound:
                    raise ValueError("guard receipt has no current repair custody binding")
            rows.append(check_public(row))
        tools = {row["action"]["tool"] for row in rows}
        if "read_source" not in tools or not tools & {"failure_groups", "correlate", "stream_inventory",
                "loader_follow", "loader_field_summary", "loader_query", "wait_capture", "capture_status", "replay_rejection"}:
            raise ValueError("source-only retry is prohibited; acquire real deterministic or authenticated research evidence")
        group = read(Path(entry["group"]))
        semantic_key = read(Path(entry["request"]))["rule"]
        gap_ids = [key for key, value in self.evidence.groups.items() if value[0] == semantic_key]
        if not gap_ids:
            return {"status": "failure_replay_required", "required_features": self.features[repair_id],
                    "next": "run failure_groups for an owning feature or select a request with replayed_gap_ids; no provider call was reserved"}
        canonical = self.semantic_attempt(entry, rows)
        seal = digest([entry["request_sha256"], canonical])
        folder = Path(self.spec["shared_ledger"]) / "EvidenceRetries" / seal
        response = folder / "Proposal.json"
        if response.exists():
            if not all(self.evidence.receipt_qualified(row["action"], row["result"]) for row in rows):
                return {"status": "acquired_evidence_no_longer_qualified", "native_acceptance": "not_established"}
            if not (folder / "Request.json").is_file() or not (folder / "Evidence.json").is_file():
                raise ValueError("saved retry has no reservation or evidence binding")
            originals = read(folder / "OriginalSources.json")
            binding = read(folder / "Evidence.json")
            if binding["evidence_sha256"] != digest(canonical) or binding["source_sha256"] != digest(originals):
                raise ValueError("saved retry input identity changed")
            saved = read(response)
            staging = None
            if saved["status"] == "candidate":
                staging = stage_candidate(folder, saved, originals, self.sources)
            return {"status": saved["status"], "retry_id": seal, "reused": True,
                    "staged": saved["status"] == "candidate", "staging": staging,
                    "gap_ids": gap_ids, "native_acceptance": "not_established"}
        if (folder / "Request.json").exists():
            return {"status": "interrupted_provider_request", "retry_id": seal}
        approved = set(self.intake["profile"]["modules"])
        source_rows = [row for row in rows if row["action"]["tool"] == "read_source"
                       and row["action"]["arguments"]["path"] in approved]
        if not source_rows or any(row["result"].get("sha256") != digest(
                self.sources.allowed(row["action"]["arguments"]["path"]).read_bytes()) for row in source_rows):
            return {"status": "source_context_required", "modules": sorted(approved),
                    "next": "read_source for a listed approved module and retry with that receipt plus acquired non-source evidence; no provider call was reserved"}
        originals = {}
        for path in self.intake["profile"]["modules"]:
            raw = self.sources.allowed(path, write=True).read_bytes()
            text = raw.decode("utf-8")
            if len(raw) > 128 * 1024 or public_source(text)[1]:
                raise ValueError("repair source is oversized or contains local-only lines")
            originals[path] = text
        if sum(len(text.encode()) for text in originals.values()) > 240 * 1024:
            raise ValueError("repair source context is oversized")
        if self.stop():
            raise InterruptedError("repair paused")
        discovery = self.evidence.discovery_cases(group, catalogue_sha256=self.intake["catalogue"]["sha256"], disclose=True)
        if not discovery:
            return {"status": "discovery_evidence_required", "native_acceptance": "not_established"}
        provider_rows = [{**row, "result": self.evidence.failures(row["action"]["arguments"]["feature"])}
                         if row["action"]["tool"] == "failure_groups" else row for row in rows]
        finding = consented({**public_finding(group["rule"], discovery), "acquired_evidence": provider_rows},
                            self.intake["profile"].get("share_failure_evidence", False))
        finding = self.evidence.provider_context(self.evidence.public_projection(finding),
            share_failure_evidence=self.intake["profile"].get("share_failure_evidence", False))
        check_public(finding)
        if not all(self.evidence.receipt_qualified(row["action"], row["result"]) for row in rows):
            return {"status": "acquired_evidence_no_longer_qualified", "native_acceptance": "not_established"}
        reserve(Path(self.spec["shared_ledger"]), folder, self.spec["authorization"], self.stop)
        record(folder / "Evidence.json", {"repair_id": repair_id, "evidence_sha256": digest(canonical),
            "source_sha256": digest(originals), "controller_revision": self.spec["controller_revision"],
            "original_request_sha256": entry["request_sha256"]})
        record(folder / "OriginalSources.json", originals)
        try:
            proposal = candidate(originals, finding, self.intake["profile"], folder, self.spec["model"], self.spec["effort"])
        except BaseException as error:
            record(folder / "Failure.json", {"error_class": type(error).__name__})
            raise
        record(response, proposal)
        staging = stage_candidate(folder, proposal, originals, self.sources) if proposal["status"] == "candidate" else None
        return {"status": proposal["status"], "retry_id": seal, "gap_ids": gap_ids,
                "acquired_receipts": len(rows), "staged": proposal["status"] == "candidate", "staging": staging,
                "next": "verify every affected gap before publication" if proposal["status"] == "candidate" else
                        "acquire an independently different scoped fact; do not retry unchanged evidence",
                "native_acceptance": "not_established"}
