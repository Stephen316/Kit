# SPDX-License-Identifier: MIT
"""Locate potential source attestations. OwnerSource independently validates each match."""
from hashlib import sha256
import json
from pathlib import Path


def MatchReports(profile, snapshot, sources):
    matches={pin:[] for pin in sources}
    if not matches:
        return matches
    config=Path(profile["config"]).absolute()
    if config.resolve(strict=True)!=config or sha256(config.read_bytes()).hexdigest()!=profile["sha256"]:
        raise ValueError("working owner config changed")
    for path in sorted((config.parent/"ProgressCapture").glob("*.json")):
        if path.resolve(strict=True)!=path:
            raise ValueError("redirected source claim")
        raw=path.read_bytes()
        claim=json.loads(raw)
        if set(claim)=={"baseline","folder","mode","normalized","revision"}:
            continue
        if claim["request"]["snapshot"]!=snapshot:
            continue
        folder=Path(claim["folder"]).absolute()
        if folder.resolve()!=folder:
            raise ValueError("redirected owner folder")
        report=folder/"Report.json"
        if not report.exists():
            continue
        data=report.read_bytes()
        relevant=matches.keys() & {a["sha256"] for a in json.loads(data)["archives"]}
        if not relevant:
            continue
        admission=(folder/"Admission.json").read_bytes()
        for pin in relevant:
            matches[pin].append(dict(config=str(config),config_sha256=profile["sha256"],
                snapshot=snapshot,claim=str(path),claim_sha256=sha256(raw).hexdigest(),
                report_sha256=sha256(data).hexdigest(),admission_sha256=sha256(admission).hexdigest()))
    return matches


def CutProfile(profile, proposal, documents):
    sources={finding["source"] for finding in proposal["findings"]} & documents.keys()
    reports=MatchReports(profile,proposal["snapshot"],sources)
    return dict(profile,working_evidence={pin:dict(documents[pin],owner_evidence=reports[pin])
                                          for pin in sorted(sources)})
