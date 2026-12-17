# SPDX-License-Identifier: MIT
"""Project an unseen working cut only after its exact native build is attested."""
from hashlib import sha256
from pathlib import Path
import sqlite3
import subprocess

from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ProjectCut import ProjectQualifiedCut
from WorkingCut import CutFindings


def MatchBuild(profile, source, pin, owner_evidence):
    Require(owner_evidence, "verified native build evidence is required for a working cut")
    from BlindBuildAttestation import OwnerSource

    config = Path(profile["config"]).resolve(strict=True)
    records = []
    for evidence in owner_evidence:
        authority = Path(evidence["config"]).resolve(strict=True)
        Require(authority == config and evidence["config_sha256"] == profile["sha256"],
                "cut build receipt belongs to a different owner configuration")
        observed = OwnerSource(pin, source, evidence)
        if observed is not None:
            records.append(observed)
    Require(records and all(record["source"] == pin and record["provenance"] == "owner_report"
                            for record in records), "no verified native build for this working cut")
    builds = {record["build"] for record in records}
    Require(len(builds) == 1, "conflicting exact native builds for working cut")
    return next(iter(builds)), records


def ProjectWorkingCut(profile, frozen_path, frozen_sha256, db, doc, document_bytes, owner_evidence, *, build):
    """Validate the working receipt and owner build before using the frozen pair."""
    result = dict(status="held", scalar_status="held", registry_admission=False,
                  portable_complete=False, native_acceptance="not_established")
    try:
        version = db.execute("pragma data_version").fetchone()
        Require(doc["strict"] is True, "working cut requires a strict reader receipt")
        findings = CutFindings(document_bytes, doc)
        Require(len(findings) == 1, "working file does not identify a unique unresolved cut owner")
        finding, = findings
        source = Path(doc["source"]).absolute()
        raw = ReadBytes(source)
        expected = doc["sha256"]
        Require(finding["source"] == expected == sha256(raw).hexdigest(), "working cut input changed")
        source_build, receipts = MatchBuild(profile, raw, expected, owner_evidence)
        Require(source_build == build, "working cut build differs from fresh qualification")
        projected = ProjectQualifiedCut(frozen_path, frozen_sha256, profile["config"], profile["sha256"], db,
                                        source, expected, finding["owner"], build=build, source_build=source_build)
        Require(projected["owner"] == finding["owner"] and projected["scope"] == finding["feature"]
                and ReadBytes(source) == raw and db.execute("pragma data_version").fetchone() == version,
                "qualified cut projection differs from the working owner or evidence changed")
        return dict(projected, build_attestations=receipts, document=doc["document"],
                    working_reader_revision=doc["revision"])
    except (ValueError, KeyError, TypeError, OSError, ImportError, sqlite3.Error, subprocess.SubprocessError) as error:
        return dict(result, reason=str(error)[:300])
