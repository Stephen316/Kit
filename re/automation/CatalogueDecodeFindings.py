# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime
import json
from pathlib import Path
import sqlite3

from InferenceInputs import checksum, parse_metadata, read_file, sha256
from ReadScoreboard import PermanentReason
from PatternControls import NEGATIVE_CONTROLS


def read_record(path, limit, expected=None):
    raw = read_file(path, limit)
    digest = sha256(raw)
    if expected is not None and digest != expected:
        raise ValueError(f"{path}: object SHA-256 mismatch")
    return parse_metadata(raw), digest


def read_object(directory, digest):
    checksum(digest)
    return read_record(directory / digest[:2] / digest, 1024 * 1024, digest)[0]


def submissions(plan, roster):
    jobs = {}
    for entry in roster["submissions"]:
        job = entry["decode"]
        if job in jobs or not entry["samples"]:
            raise ValueError("the submission roster must bind each job once")
        cases = {}
        applications = set()
        for case in entry["samples"]:
            sample = plan["samples"][case]
            application = sample["application"]
            applications.add(application)
            case_id = sample["case"]["id"]
            if case_id in cases or case != f"{application}:{case_id}":
                raise ValueError("the submission roster contains an inconsistent case identity")
            feature = sample["feature"]
            feature_plan = plan.get("features", {}).get(application, {}).get(feature, {})
            recipe = sample["case"].get("recipe")
            is_control = application == "solidworks" and recipe in NEGATIVE_CONTROLS
            if case in feature_plan.get("control_samples", []) and not is_control:
                raise ValueError(f"{case}: control role disagrees with recipe identity")
            cases[case_id] = case, feature, recipe, is_control
        if len(applications) != 1:
            raise ValueError("the submission roster mixes applications for one decode job")
        application = applications.pop()
        if application not in {"solidworks", "fusion"} or (application == "solidworks" and len(cases) != 1):
            raise ValueError("the submission roster has an unsupported decode batch")
        jobs[job] = application, cases, set(entry["capture"])
    return jobs


def attempt_rows(ledger, since, until):
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True, timeout=5)) as db:
        db.row_factory = sqlite3.Row
        return db.execute(
            """SELECT a.id, a.job_id, a.generation, a.number, a.fingerprint,
                      a.receipt, j.definition, j.definition_hash
               FROM attempts AS a JOIN jobs AS j ON j.id = a.job_id
               WHERE a.outcome = 'completed' AND a.ended >= ? AND a.ended < ?
                     AND a.job_id LIKE 'catalogue-decode:%'
               ORDER BY a.job_id, a.generation, a.number""",
            (since, until),
        ).fetchall()


def accepted_result(objects, row, application, dependencies):
    receipt = read_object(objects, row["receipt"])
    identifiers = {
        "execution_id": row["id"], "job_id": row["job_id"], "generation": row["generation"],
        "attempt": row["number"], "fingerprint": row["fingerprint"], "outcome": "completed",
    }
    snapshot = receipt["snapshot"]
    definition = parse_metadata(row["definition"])
    if (
        receipt["receipt_version"] != 1
        or any(receipt[key] != value for key, value in identifiers.items())
        or sha256(row["definition"].encode("utf-8")) != row["definition_hash"]
        or snapshot["definition_hash"] != row["definition_hash"]
        or definition["id"] != row["job_id"]
        or definition["kind"] != "catalogue.decode"
        or definition["options"] != {"application": application}
        or len(snapshot["dependencies"]) != 1
        or set(snapshot["dependencies"]) != set(definition["depends_on"])
        or not set(snapshot["dependencies"]) <= dependencies
    ):
        raise ValueError(f"{row['job_id']}: decode receipt differs from the ledger or plan")
    digest = receipt["result_sha256"]
    envelope = read_object(objects, digest)
    result = envelope["result"]
    records = result["records"]
    execution = {
        "definition_sha256": row["definition_hash"],
        "fingerprint": row["fingerprint"],
        "input_sha256": {name: item["sha256"] for name, item in snapshot["inputs"].items()},
        "rule_version": receipt["rule_version"],
        "tool_version": receipt["tool_version"],
    }
    if (
        envelope["session_version"] != 1 or result["outcome"] != "completed"
        or records["execution"] != execution or not records["samples"]
    ):
        raise ValueError(f"{row['job_id']}: decode result differs from the accepted execution")
    return records, digest, receipt["tool_version"]


def case_records(records, application, cases):
    if application == "solidworks":
        yield next(iter(cases.values())), records["samples"]
        return
    by_case = {case_id: [] for case_id in cases}
    for record in records["samples"]:
        role = record["file"].split(".")
        if (
            len(role) != 4 or role[:2] != ["native", "phase-b"]
            or role[2] not in by_case
            or records["execution"]["input_sha256"].get(record["file"]) != record["source_sha256"]
        ):
            raise ValueError("Fusion decode file differs from its submitted case and input")
        by_case[role[2]].append(record)
    if any(not reads for reads in by_case.values()):
        raise ValueError("Fusion decode result omits a submitted case")
    for case_id, reads in by_case.items():
        yield cases[case_id], reads


class Finding:
    def __init__(self):
        self.observations = 0
        self.sources = set()
        self.cases = set()
        self.revisions = set()
        self.exemplars = {}

    def add(self, source, case, evidence):
        self.observations += 1
        self.sources.add(source)
        self.cases.add(case)
        revision = evidence["decoder_revision"]
        self.revisions.add(revision)
        self.exemplars.setdefault(revision, evidence)

    def report(self, key):
        return {
            "path": key[0], "reason": key[1],
            "observations": self.observations,
            "unique_source_files": len(self.sources),
            "unique_cases": len(self.cases),
            "recurring_across_cases": len(self.cases) > 1,
            "decoder_revisions": sorted(self.revisions),
            "exemplars": [self.exemplars[revision] for revision in sorted(self.revisions)],
        }


class Feature:
    def __init__(self):
        self.cases = set()
        self.sources = set()
        self.jobs = set()
        self.outcomes = Counter()
        self.findings = {}
        self.qualification = {}

    def add(self, reads, case, exemplar):
        self.jobs.add(exemplar["receipt_sha256"])
        self.cases.add(case)
        for record in reads:
            source = checksum(record["source_sha256"])
            self.sources.add(source)
            self.outcomes[record["status"]] += 1
            evidence = {**exemplar, "file": record["file"], "source_sha256": source}
            issues = {(issue["path"], issue["reason"]) for issue in record.get("unresolved", [])}
            if record["status"] == "unsupported":
                issues.add(("", "reader_refusal"))
                evidence["reader_refusal"] = record["reason"]
            for key in sorted(issues):
                target = self.qualification if key == ("", PermanentReason) else self.findings
                target.setdefault(key, Finding()).add(source, case, evidence)

    def report(self):
        def ranked(findings):
            ordered = sorted(findings, key=lambda key: (-len(findings[key].cases), key))
            return [findings[key].report(key) for key in ordered]

        return {
            "completed_attempts": len(self.jobs),
            "unique_cases": len(self.cases),
            "unique_source_files": len(self.sources),
            "file_outcomes": dict(self.outcomes),
            "findings": ranked(self.findings),
            "qualification_blockers": ranked(self.qualification),
        }


def collect(directories, since, until):
    features = {}
    negative_controls = {}
    sources = []
    for directory in directories:
        plan, plan_digest = read_record(directory / "AuthoringPlan.json", 32 * 1024 * 1024)
        roster, roster_digest = read_record(directory / "AuthoringSubmissions.json", 32 * 1024 * 1024)
        jobs = submissions(plan, roster)
        store = directory / "Store"
        rows = attempt_rows(store / "ledger.sqlite3", since, until)
        sources.append({
            "directory": str(directory), "authoring_plan_sha256": plan_digest,
            "submissions_sha256": roster_digest, "source_revision": plan["source_revision"],
            "completed_attempts": len(rows),
        })
        for row in rows:
            application, cases, dependencies = jobs[row["job_id"]]
            records, digest, revision = accepted_result(store / "objects", row, application, dependencies)
            for (case, feature, recipe, is_control), reads in case_records(records, application, cases):
                exemplar = {
                    "directory": str(directory), "job": row["job_id"], "case": case,
                    "generation": row["generation"], "attempt": row["number"],
                    "decoder_revision": revision, "receipt_sha256": row["receipt"],
                    "result_sha256": digest,
                }
                if is_control:
                    bucket = negative_controls.setdefault((application, feature, recipe), Feature())
                else:
                    bucket = features.setdefault((application, feature), Feature())
                bucket.add(reads, case, exemplar)
    report = {
        "schema_version": 1,
        "scope": "offline_catalogue_decoder_findings",
        "qualification": "not_assessed",
        "sources": sources,
        "features": [
            {"application": key[0], "feature": key[1], **features[key].report()}
            for key in sorted(features)
        ],
    }
    if negative_controls:
        report["negative_controls"] = [
            {"application": application, "feature": feature, "recipe": recipe, **bucket.report()}
            for (application, feature, recipe), bucket in sorted(negative_controls.items())
        ]
    return report


def utc_time(value):
    try:
        timestamp = datetime.fromisoformat(value)
        if timestamp.utcoffset() is None:
            raise ValueError
        return timestamp.timestamp()
    except (ValueError, OverflowError) as error:
        raise argparse.ArgumentTypeError("use an ISO-8601 timestamp with a timezone") from error


def main():
    parser = argparse.ArgumentParser(description="Group traceable findings from completed catalogue decode attempts")
    parser.add_argument("directory", nargs="+", type=Path, help="authoring run directory")
    parser.add_argument("--since", type=utc_time, default=0.0, help="inclusive timestamp")
    parser.add_argument("--until", type=utc_time, default=float("inf"), help="exclusive timestamp")
    args = parser.parse_args()
    if args.since >= args.until:
        parser.error("--until must follow --since")
    try:
        directories = sorted({directory.resolve(strict=True) for directory in args.directory})
        result = collect(directories, args.since, args.until)
    except (KeyError, OSError, TypeError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"catalogue decode findings: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
