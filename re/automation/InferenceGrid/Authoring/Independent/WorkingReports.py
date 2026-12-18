# SPDX-License-Identifier: MIT
"""Locate potential source attestations. OwnerSource independently validates each match."""
from hashlib import sha256
import json
from pathlib import Path


def LookupReports(spec,snapshot,sources):
    profiles={}
    for key in ("extrusion_owner","cut_owner","blind_owner","radius_owner","midplane_owner",
                "hole_termination_owner","hole_support_owner","hole_depth_owner","face_occurrence_owner"):
        profile=spec.get(key) or {}
        if profile.get("config") and profile.get("sha256"):
            profiles[(profile["config"],profile["sha256"])]=profile
    matches={pin:[] for pin in sources}
    failures={}
    for profile in profiles.values():
        try:
            rows=MatchReports(profile,snapshot,matches)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError):
            rows={}
            for pin in matches:
                try:
                    rows.update(MatchReports(profile,snapshot,[pin]))
                except (ValueError,TypeError,KeyError,OSError,RuntimeError) as exc:
                    failures[pin]=str(exc)[:240]
        for pin,items in rows.items():
            matches[pin].extend(items)
    def Lookup(pin):
        if pin in failures:
            raise ValueError(failures[pin])
        return matches[pin]
    return Lookup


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
        try:
            claim=json.loads(raw)
        except (ValueError,TypeError):
            if any(pin.encode("ascii") in raw for pin in matches):
                raise ValueError("malformed relevant owner claim")
            continue
        if not isinstance(claim,dict):
            continue
        if set(claim)=={"baseline","folder","mode","normalized","revision"}:
            continue
        request=claim.get("request")
        if isinstance(request,dict) and request.get("snapshot") not in (None,snapshot):
            continue
        folder_value=claim.get("folder")
        if not isinstance(folder_value,str):
            if any(pin.encode("ascii") in raw for pin in matches):
                raise ValueError("malformed relevant owner claim")
            continue
        folder=Path(folder_value).absolute()
        if folder.resolve()!=folder:
            raise ValueError("redirected owner folder")
        report=folder/"Report.json"
        if not report.exists():
            continue
        try:
            data=report.read_bytes()
        except OSError:
            continue
        try:
            payload=json.loads(data)
        except (ValueError,TypeError):
            if any(pin.encode("ascii") in data for pin in matches):
                raise ValueError("malformed relevant owner report")
            continue
        if not isinstance(payload,dict) or not isinstance(payload.get("archives"),list):
            if any(pin.encode("ascii") in data for pin in matches):
                raise ValueError("malformed relevant owner report")
            continue
        relevant=matches.keys() & {a.get("sha256") for a in payload["archives"] if isinstance(a,dict)}
        if not relevant:
            continue
        if not isinstance(request,dict) or request.get("snapshot")!=snapshot:
            raise ValueError("malformed relevant owner claim")
        if any(not isinstance(a,dict) or not isinstance(a.get("sha256"),str) for a in payload["archives"]):
            raise ValueError("malformed relevant owner report")
        admission_path=folder/"Admission.json"
        if not admission_path.exists():
            continue
        try:
            admission=admission_path.read_bytes()
        except OSError:
            continue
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
