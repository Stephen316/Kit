# SPDX-License-Identifier: MIT
from pathlib import Path
from hashlib import sha256
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaptureTools.Catalogue.SolidWorks.SolidBatchSize import KSolidBatchCases
from CaptureTools.Catalogue.SolidWorks.PrepareBatch import CheckPrerequisiteSource
from Records import digest


def Identity(case):
    return case["recipe"], digest(case)[:16]


def NextDocumentBatch(documents, reports, *, limit=KSolidBatchCases):
    """Select one ready batch from the owner's pinned, already verified run history."""
    if type(limit) is not int or not 1 <= limit <= KSolidBatchCases or not documents:
        raise ValueError("invalid document batch request")
    nodes, parents = {}, {}
    for request in documents:
        case = ValidateSolid(request)
        key = Identity(case)
        if case.get("document_kind") not in ("assembly", "drawing") or key in nodes:
            raise ValueError("expected distinct document requests")
        nodes[key], parents[key] = case, set()
        for edge in case["prerequisites"]:
            part = ValidateSolid({"recipe": edge["recipe"]})
            parent = Identity(part)
            if (edge["kind"] != "part" or "file" in edge or parent[1] != edge["case"]
                    or part.get("document_kind", "part") != "part"):
                raise ValueError("prerequisite has no exact default part recipe")
            nodes[parent], parents[parent] = part, set()
            parents[key].add(parent)
    seen, failed, files, captured = set(), {}, {}, {}
    for report in reports:
        case = report["case"]
        key = Identity(case)
        if key in seen or key not in nodes or digest(nodes[key]) != digest(case):
            raise ValueError("foreign or repeated capture outcome")
        seen.add(key)
        if "native_rejection" in report:
            failed[key] = str(report["native_rejection"])
            continue
        if report.get("verification_mode") != "fresh_process" or report.get("application") != "solidworks":
            raise ValueError("document stages require fresh-process capture reports")
        if parents[key]:
            captured[key] = ValidateSolid(report["measurements"]["configured_case"])
            continue
        name = key[0] + "-solidworks-baseline-a.SLDPRT"
        row, = [item for item in report["archives"] if item["file"] == name]
        source = Path(row["path"])
        if not source.is_absolute() or source.name != name or source.is_symlink():
            raise ValueError("invalid baseline location")
        try:
            content = source.read_bytes()
        except OSError as error:
            failed[key] = f"verified baseline unavailable: {type(error).__name__}"
            continue
        if sha256(content).hexdigest() != row["sha256"]:
            raise ValueError("baseline changed after capture")
        CheckPrerequisiteSource(source, content, *key, "part")
        files[key] = {"path": source, "sha256": row["sha256"]}
    for key, deps in parents.items():
        if key in seen and not deps <= files.keys():
            raise ValueError("document outcome lacks its prerequisite history")
        if key in captured:
            expected = []
            for edge in nodes[key]["prerequisites"]:
                file = files[(edge["recipe"], edge["case"])]
                pin = file["sha256"]
                expected.append({**edge, "sha256": pin, "file": f"Prerequisites/{pin}/{file['path'].name}"})
            if captured[key] != {**nodes[key], "prerequisites": expected}:
                raise ValueError("document used a different prerequisite snapshot")
        if deps & failed.keys():
            failed[key] = "prerequisite rejected"
    ready = sorted(k for k in nodes if k not in seen and k not in failed and parents[k] <= files.keys())
    batch = ready[:limit]
    return {
        "cases": [nodes[k] for k in batch],
        "sources": {p: files[p] for k in batch for p in sorted(parents[k])},
        "held": failed,
        "state": "ready" if batch else "held" if failed else "drained",
    }
