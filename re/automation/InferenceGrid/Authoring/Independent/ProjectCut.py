# SPDX-License-Identifier: MIT
"""Project an exact P04 owner after fresh conditional-cut qualification."""
from hashlib import sha256
from pathlib import Path

from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ProgressCapture import Read
from ReplayRetained import Candidates, Result
from WorkingCut import IsCut, SIGNATURE_FIELDS


def InspectCut(raw, owner_id=None, *, measured=None):
    """Bind the byte grammar to one strict typed owner and its local record."""
    from convert import open_document
    from CutTermination import decode

    value = decode(raw) if measured is None else measured
    document = open_document(raw, source_format="solidworks.sldprt", strict=True,
                             include_brep=False, include_tessellation=False)
    owners = [item for item in document.feature_timeline
              if item.attributes.get("native_object_id") == value["owner"]
              and (owner_id is None or item.id == owner_id)]
    Require(len(owners) == 1, "conditional cut has no unique typed owner")
    owner, = owners
    signature = {key: owner.attributes.get(key) for key in SIGNATURE_FIELDS}
    Require(getattr(owner.kind, "value", None) == "extrusion"
            and getattr(owner.operation, "value", None) == "cut"
            and IsCut(signature) and owner.attributes.get("native_object_id") == value["owner"]
            and owner.attributes.get("profile_native_id") == value["profile"]
            and signature["termination_code"] == value["end_condition"],
            "conditional cut typed identity differs from archive owner")
    spans = owner.provenance.spans if owner.provenance else ()
    records = [span for span in spans if span.stream == value["stream"] and span.record_kind == "feature-record"]
    Require(len(records) == 1, "conditional cut owner record is missing or ambiguous")
    record, = records
    boundary = record.offset + record.length
    offset = value["termination_offset"]
    Require(record.offset <= offset <= boundary - 4, "cut termination is outside the owner record")
    depth = value["depth_offset"]
    if value["end_condition"] == 0:
        Require(type(depth) is int and record.offset <= depth <= boundary - 8 and value["depth_m"] > 0,
                "blind depth is outside the owner record")
    else:
        Require(depth is None and value["depth_m"] is None, "through-all has depth")
    return dict(owner=owner.id, scope=signature,
                termination="blind" if value["end_condition"] == 0 else "through_all",
                depth_m=value["depth_m"], stream=value["stream"],
                termination_offset=offset, depth_offset=depth)


def KnownRetainedCut(state, source):
    groups, _, _ = Candidates(state, None)
    batches = {}
    for group in groups.values():
        for run, identity, sample, history in group:
            if sample["case"]["recipe"] != "P04":
                continue
            job = history["jobs"][0]
            key = (run, job["result"])
            if key not in batches:
                capture = Result(run / "Store", job, "capture.catalogue.solidworks.batch")
                batches[key] = capture["result"]["records"]["cases"]
            if any(archive["sha256"] == source for archive in batches[key][identity]["archives"].values()):
                return True
    return False


def ProjectQualifiedCut(proposal_path, proposal_sha256, config_path, config_sha256, db,
                        source_path, source_sha256, owner_id, *, build, source_build=None):
    """Apply the freshly verified conditional grammar to an unseen cut owner."""
    from QualifyCut import QualifyCutPair

    Require(isinstance(owner_id, str) and owner_id, "exact working cut owner is required")
    Require(source_build is None or source_build == build, "working cut build differs from qualification")
    source_path = Path(source_path).absolute()
    raw = ReadBytes(source_path)
    Require(sha256(raw).hexdigest() == source_sha256, "working cut source changed")
    version = db.execute("pragma data_version").fetchone()
    qualification = QualifyCutPair(proposal_path, proposal_sha256, config_path, config_sha256, db, build=build)
    Require(qualification["status"] == "qualified_conditional_cut"
            and qualification["exposure"] == "fresh_independent_pair"
            and qualification["scalar_status"] == "held" and qualification["registry_admission"] is False,
            "conditional cut qualification is unavailable")

    from convert.adapters.solidworks import SldprtArchive

    result = InspectCut(raw, owner_id)
    Require(result["scope"] in qualification["scopes"], "cut schema or termination is outside fresh qualification")
    stream = SldprtArchive.from_bytes(raw).streams[result["stream"]]
    tokens = {"archive:" + source_sha256, "resolved:" + sha256(stream).hexdigest()}
    measured = {token for case in qualification["cases"] for token in case["tokens"]}
    Require(tokens.isdisjoint(measured) and all(db.execute(
        "SELECT 1 FROM exposure WHERE token=? LIMIT 1", (token,)).fetchone() is None for token in tokens),
        "working cut source overlaps prior exposure or validation")

    config = Path(config_path).resolve(strict=True)
    config_before = Read(config, config_sha256)
    status = config.parent / "Status.json"
    frozen = Read(status, qualification["snapshot"])
    Require(not KnownRetainedCut(frozen, source_sha256), "working cut source is a retained capture")
    for case, expected in zip(qualification["cases"], qualification["report_sha256"], strict=True):
        claim = Read(config.parent / "ProgressCapture" / case["source"])
        Require(sha256(ReadBytes(Path(claim["folder"]) / "Report.json")).hexdigest() == expected,
                "fresh cut report changed during projection")
    Require(ReadBytes(source_path) == raw and Read(config, config_sha256) == config_before
            and Read(status, qualification["snapshot"]) == frozen
            and sha256(ReadBytes(Path(proposal_path).absolute())).hexdigest() == proposal_sha256
            and db.execute("pragma data_version").fetchone() == version,
            "conditional cut projection evidence changed")
    return dict(result, status="provisional", source=source_sha256, evidence="qualified_conditional_cut",
                build=source_build, build_status="unknown" if source_build is None else "matches_independent_evidence",
                qualification_build=build, proposal_sha256=proposal_sha256,
                report_sha256=qualification["report_sha256"], scalar_status="held", registry_admission=False,
                portable_complete=False, native_acceptance="not_established")
