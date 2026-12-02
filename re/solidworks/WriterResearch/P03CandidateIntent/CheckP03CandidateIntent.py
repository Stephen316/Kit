"""Compare a pinned P03 constrained Boss candidate to its requested neutral model."""

from argparse import ArgumentParser
from hashlib import sha256
from json import dumps
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from SemanticComparison import (
    DOCUMENT_BYTES,
    QUANTITIES,
    bounded_json,
    compare_documents,
    pinned_bytes,
)
from convert import open_document
from interchange.document.Models.DocumentModel import CadDocument


def target_document(request_bytes):
    request = bounded_json(request_bytes)
    if not isinstance(request, dict) or not isinstance(
        target := request.get("target_document"), str
    ):
        raise ValueError("P03 request does not contain its target document")
    payload = target.encode("utf-8")
    digest = sha256(payload).hexdigest()
    if digest != request.get("target_json_sha256"):
        raise ValueError("P03 request target document differs from its stored SHA-256")
    bounded_json(payload)
    return CadDocument.from_json(target), digest


def graph_comparison(first, second):
    if first.units != "mm" or second.units != "mm":
        raise ValueError("P03 intent comparison requires millimetre documents")
    return compare_documents(
        first, second, dict.fromkeys(QUANTITIES, 0), "mm", "mm", 100000
    )


def source_comparisons(arguments, request, target, design, full, options):
    if arguments.source is None and arguments.source_sha256 is None:
        return None
    if arguments.source is None or arguments.source_sha256 is None:
        raise ValueError(
            "P03 source and independently recorded source SHA-256 are both required"
        )
    evidence = bounded_json(request).get("source_evidence")
    if (
        not isinstance(evidence, dict)
        or evidence.get("source_sha256") != arguments.source_sha256
    ):
        raise ValueError("P03 source SHA-256 differs from the request's bound source")
    source = pinned_bytes(arguments.source, arguments.source_sha256, DOCUMENT_BYTES)
    source_design = open_document(
        source, include_brep=False, include_tessellation=False, **options
    )
    source_full = open_document(source, **options)
    return {
        "source_sha256": arguments.source_sha256,
        "source_design_json_sha256": sha256(
            source_design.to_json().encode("utf-8")
        ).hexdigest(),
        "source_full_json_sha256": sha256(
            source_full.to_json().encode("utf-8")
        ).hexdigest(),
        "candidate_full_json_sha256": (
            sha256(full.to_json().encode("utf-8")).hexdigest()
            if full is not None
            else None
        ),
        "source_to_target_intent": graph_comparison(source_design, target),
        "source_to_candidate_design": graph_comparison(source_design, design),
        "source_to_candidate_full": (
            graph_comparison(source_full, full) if full is not None else None
        ),
    }


def check_candidate(arguments):
    request = pinned_bytes(arguments.request, arguments.request_sha256, DOCUMENT_BYTES)
    candidate = pinned_bytes(
        arguments.candidate, arguments.candidate_sha256, DOCUMENT_BYTES
    )
    target, target_sha256 = target_document(request)
    read_options = {"source_format": "solidworks.sldprt", "strict": True}
    try:
        full = open_document(candidate, **read_options)
    except ValueError as error:
        full = None
        full_read = {"status": "refused", "reason": str(error)}
    else:
        full_read = {
            "status": "decoded",
            "body_count": len(full.bodies),
            "brep_present": full.brep is not None,
            "retained_payload_count": len(full.brep_payloads),
        }
    design = open_document(
        candidate, include_brep=False, include_tessellation=False, **read_options
    )
    comparison = graph_comparison(target, design)
    source_report = source_comparisons(
        arguments, request, target, design, full, read_options
    )
    return {
        "schema": "kit.research.solidworks.p03-candidate-intent.v1",
        "request_sha256": arguments.request_sha256,
        "candidate_sha256": arguments.candidate_sha256,
        "target_json_sha256": target_sha256,
        "candidate_design_json_sha256": sha256(
            design.to_json().encode("utf-8")
        ).hexdigest(),
        "candidate_full_read": full_read,
        "intent_comparison": comparison,
        **({"source_comparisons": source_report} if source_report is not None else {}),
        "native_acceptance": "not_established",
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--request-sha256", required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--candidate-sha256", required=True)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--source-sha256")
    arguments = parser.parse_args()
    try:
        report = check_candidate(arguments)
    except (OSError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(dumps(report, sort_keys=True, allow_nan=False))
    comparison = report["intent_comparison"]
    full_read = report["candidate_full_read"]
    equivalent = comparison["status"] == "equal_observed_graph"
    if source_report := report.get("source_comparisons"):
        equivalent = equivalent and all(
            source_report[key] is not None
            and source_report[key]["status"] == "equal_observed_graph"
            for key in ("source_to_candidate_design", "source_to_candidate_full")
        )
    return 0 if equivalent and full_read.get("brep_present") else 2


if __name__ == "__main__":
    raise SystemExit(main())
