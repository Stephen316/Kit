# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import argparse
import json
import os
import sys
from time import monotonic_ns
from pathlib import Path
from functools import partial

from InferenceInputs import (
    SPLITS,
    checksum,
    observations,
    read_input,
    read_json_input,
    read_plan,
    sha256,
)
from ReaderEvidence import reader_evidence
from Records import canonical, digest, label
from NativeLayoutInference import KIND as LAYOUT_KIND, evaluate as evaluate_layout
from InferenceSession import read_session
from InferenceGroup import run_rescans
from Sessions import write_private

FIELD_KIND = "inference.fields"
GAP_KIND = "inference.paired-gap"
RESCAN_KIND = "inference.rescan"
FORMATS = {"fusion.f3d", "solidworks.sldprt"}
ARCHIVE_LIMIT = 64 * 1024 * 1024


def evaluate_gap(scope, report, report_sha256):
    if {"native_grid", "continued_from_receipt", "grid_from_receipt"} & report.keys():
        raise ValueError("native grid claims require an authenticated receipt")
    sources = report["affected_archives"]
    status = report["status"]
    if (
        type(report["inference_version"]) is not int
        or report["inference_version"] != 1
        or report["scope"] != scope
        or status not in {"refuted", "corroborated", "needs-distinguishing-evidence"}
        or not isinstance(sources, dict)
        or not 2 <= len(sources) <= 48
        or set(sources.values()) != FORMATS
    ):
        raise ValueError("invalid paired discovery gap or archive scope")
    if status != "needs-distinguishing-evidence":
        evidence = report.get(
            "counterexamples" if status == "refuted" else "corroboration"
        )
        if not isinstance(evidence, dict) or not evidence:
            raise ValueError("a resolved observation must record its paired evidence")
        outcome = "completed"
        reason = "recorded the paired evidence for the assessed hypothesis"
    else:
        if (
            not isinstance(report.get("requested_grid"), dict)
            or not report["requested_grid"]
        ):
            raise ValueError("an unresolved gap must identify distinguishing work")
        outcome = "waiting_evidence"
        reason = "shared gap needs the pinned distinguishing application grid"
    records = {
        "inference_version": 1,
        "kind": GAP_KIND,
        "scope": scope,
        "source_sha256": sorted(checksum(pin) for pin in sources),
        "report_sha256": checksum(report_sha256),
        "assessment": report,
    }
    return outcome, reason, records


def evaluate(plan, streams, plan_sha256):
    from InferenceSearch import search_fields

    groups = {split: [] for split in SPLITS}
    for observation in observations(plan):
        sample = {
            key: value
            for key, value in observation.items()
            if key not in {"split", "role"}
        }
        sample["data"] = streams[observation["role"]]
        groups[observation["split"]].append(sample)
    result = search_fields(
        groups["discovery"],
        groups["holdout"],
        challenges=groups["challenge"],
        encodings=plan["encodings"],
        tolerance=plan["tolerance"],
        confounds=plan["confounds"],
    )
    return {
        "inference_version": 1,
        "kind": FIELD_KIND,
        "scope": plan["scope"],
        "quantity": plan["quantity"],
        "plan_sha256": checksum(plan_sha256),
        "provenance": plan["provenance"],
        "source_sha256": sorted({item["sha256"] for item in plan["observations"]}),
        "assessment": result,
    }


def scan_archive(scope, assessment, content, source_format):
    source_hash = sha256(content)
    if (
        source_format not in FORMATS
        or assessment.get("inference_version") != 1
        or assessment.get("kind") not in {FIELD_KIND, GAP_KIND}
        or assessment.get("scope") != scope
        or source_hash not in assessment.get("source_sha256", ())
    ):
        raise ValueError("archive is outside the affected inference scope")
    if assessment["kind"] == GAP_KIND:
        sources = assessment["assessment"]["affected_archives"]
        if not isinstance(sources, dict) or sources.get(source_hash) != source_format:
            raise ValueError("rescan source format differs from its paired assessment")
    source = str(Path(__file__).resolve().parents[2] / "src")
    if source not in sys.path:
        sys.path.insert(0, source)
    from convert import open_document

    started = monotonic_ns()
    document = open_document(
        content,
        source_format=source_format,
        strict=source_format == "solidworks.sldprt",
        include_brep=False,
        include_tessellation=False,
    )
    neutral = document.to_json(indent=None)
    finished = monotonic_ns()
    evidence = reader_evidence(json.loads(neutral))
    issues = sorted({(item["path"], item["reason"]) for item in evidence["unresolved"]})
    return {
        "inference_version": 1,
        "kind": RESCAN_KIND,
        "scope": scope,
        "source_sha256": source_hash,
        "assessment_sha256": digest(assessment),
        "neutral_sha256": sha256(neutral.encode("utf-8")),
        "decoder_execution": {"pid": os.getpid(), "started_monotonic_ns": started, "finished_monotonic_ns": finished},
        "counts": evidence["counts"],
        "unresolved": [{"path": path, "reason": reason} for path, reason in issues],
    }


def run(session, resident=None, parallel=1):
    session = session.resolve()
    group = session / "group.json"
    if group.exists() or group.is_symlink():
        if resident is not None and parallel > 1:
            raise ValueError("parallel members require independent worker decoders")
        run_rescans(session, RESCAN_KIND, partial(run_member, resident=resident), parallel)
    else:
        run_member(session, *read_session(session), resident=resident)


def run_member(session, packet, execution, *, resident=None, result_path=None):
    job = packet["job"]
    inputs = packet["inputs"]
    options = job["options"]
    if resident is not None and job["kind"] == RESCAN_KIND and options.get("source_format") == "solidworks.sldprt":
        from CatalogueReader.Request import request_session

        request_session(resident, session)
        return
    scope = label(options["scope"])
    outcome = "completed"
    if job["kind"] == FIELD_KIND and set(options) == {"scope"}:
        records = evaluate(*read_plan(session, inputs, scope))
        reason = "recorded the frozen discovery hypotheses and distinguishing evidence"
    elif job["kind"] == LAYOUT_KIND and set(options) == {"scope"}:
        records = evaluate_layout(session, inputs, scope)
        reason = "compared native saved carrier records to pinned loader declarations"
    elif job["kind"] == GAP_KIND:
        from InferenceGrid.Evidence import KScopeGap, ObserveGrid

        attached = scope == KScopeGap and set(options) == {"scope", "grid_from_receipt"}
        if not attached and (set(options) != {"scope"} or set(inputs) != {"plan"}):
            raise ValueError("paired gap inputs do not match the assessment mode")
        report = read_json_input(session, inputs["plan"])
        if scope == KScopeGap and (
            report.get("status") != "needs-distinguishing-evidence"
            or "native_grid" in report
        ):
            raise ValueError(
                "the scope hypothesis requires authenticated grid evidence"
            )
        outcome, reason, records = evaluate_gap(scope, report, inputs["plan"]["sha256"])
        if attached:
            records["assessment"] = {
                **report,
                "native_grid": ObserveGrid(session, packet, report),
                "continued_from_receipt": checksum(options["grid_from_receipt"]),
            }
            reason = "verified Fusion scope observations and still needs saved target policy evidence"
    elif (
        job["kind"] == RESCAN_KIND
        and set(options) == {"scope", "source_format", "source_sha256"}
        and set(inputs) == {"assessment", "source"}
    ):
        completed = read_json_input(session, inputs["assessment"])
        result = completed.get("result")
        if (
            completed.get("session_version") != 1
            or not isinstance(result, dict)
            or result.get("outcome") != "completed"
            or not isinstance(result.get("records"), dict)
        ):
            raise ValueError("rescan requires a completed inference runner result")
        expected = checksum(options["source_sha256"])
        if inputs["source"]["sha256"] != expected:
            raise ValueError("rescan source differs from its scheduled archive pin")
        assessment = result["records"]
        if (
            assessment.get("kind") not in {FIELD_KIND, GAP_KIND}
            or assessment.get("scope") != scope
        ):
            raise ValueError("rescan assessment differs from the scheduled scope")
        if expected in assessment["source_sha256"]:
            records = scan_archive(
                scope,
                assessment,
                read_input(session, inputs["source"], ARCHIVE_LIMIT),
                options["source_format"],
            )
            reason = "rescanned a pinned source in the affected inference scope"
        else:
            records = {
                "inference_version": 1,
                "kind": RESCAN_KIND,
                "scope": scope,
                "source_sha256": expected,
                "assessment_sha256": digest(assessment),
                "status": "no_longer_affected",
            }
            reason = "the updated inference scope does not include this source"
    else:
        raise ValueError("inference session does not match a registered job kind")
    write_private(
        session / "result.json" if result_path is None else result_path,
        {
            "outcome": outcome,
            "reason": reason,
            "records": {
                **records,
                "execution": execution,
                "semantic_qualification": "unverified",
                "native_acceptance": "not_established",
                "portable_complete": False,
            },
        },
    )


def result_schema():
    pin_schema = {"type": "string", "minLength": 64, "maxLength": 64}
    return {
        "type": "object",
        "required": [
            "inference_version",
            "kind",
            "scope",
            "source_sha256",
            "execution",
        ],
        "properties": {
            "inference_version": {"type": "integer", "const": 1},
            "kind": {"enum": [FIELD_KIND, GAP_KIND, RESCAN_KIND, LAYOUT_KIND]},
            "scope": {"type": "string", "minLength": 1, "maxLength": 128},
            "source_sha256": {
                "type": ["array", "string"],
                "items": {"type": "string", "minLength": 64, "maxLength": 64},
                "minLength": 64,
                "maxLength": 64,
            },
            "execution": {
                "type": "object",
                "required": [
                    "definition_sha256",
                    "fingerprint",
                    "rule_version",
                    "tool_version",
                    "input_sha256",
                ],
                "additionalProperties": False,
                "properties": {
                    "definition_sha256": pin_schema,
                    "fingerprint": pin_schema,
                    "rule_version": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 128,
                    },
                    "tool_version": {
                        "type": "string",
                        "minLength": 1,
                        "maxLength": 128,
                    },
                    "input_sha256": {
                        "type": "object",
                        "additionalProperties": pin_schema,
                    },
                },
            },
        },
    }


def main():
    parser = argparse.ArgumentParser(
        description="Run a pinned deterministic research inference or rescan"
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--schema", action="store_true")
    mode.add_argument("session", nargs="?", type=Path)
    parser.add_argument("--resident-directory", type=Path)
    parser.add_argument("--parallel-members", type=int, choices=range(1, 21), default=1)
    arguments = parser.parse_args()
    try:
        if arguments.schema:
            print(canonical(result_schema()))
        else:
            run(arguments.session, arguments.resident_directory, arguments.parallel_members)
    except (OSError, ValueError, TypeError, KeyError, ArithmeticError) as error:
        parser.exit(1, f"inference refused: {error}\n")


if __name__ == "__main__":
    main()
