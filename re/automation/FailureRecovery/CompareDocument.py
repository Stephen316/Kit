# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256
from json import loads

from ReaderEvidence import reader_evidence
from NativeSourceEvidence import native_source_evidence


def CompareDocument(content, document, neutral, evidence):
    common = {
        "source_sha256": sha256(content).hexdigest(),
        "portable_complete": False,
        "native_acceptance": "not_established",
    }
    if document["status"] != "parsed":
        return {
            **common,
            **document,
            "status": "unsupported" if document["deterministic"] else "decode_error",
            "native_source_evidence": (
                native_source_evidence(None, evidence) if evidence is not None else None
            ),
        }
    if sha256(neutral.encode()).hexdigest() != document["neutral_sha256"]:
        raise ValueError("cached neutral bytes differ from their deterministic receipt")
    parsed = loads(neutral)
    if parsed.get("source", {}).get("sha256") != common["source_sha256"]:
        raise ValueError("cached neutral document belongs to another source")
    checked = reader_evidence(parsed, native_evidence=evidence)
    issues = sorted(
        {(entry["path"], entry["reason"]) for entry in checked["unresolved"]}
    )
    return {
        **common,
        "neutral_sha256": document["neutral_sha256"],
        "status": "unresolved" if issues else "read",
        "deterministic": True,
        "two_read_attempts": 2,
        "portable_complete": checked["portable_complete"],
        "native_acceptance": checked["native_acceptance"],
        "native_source_evidence": checked.get("native_source_evidence"),
        "counts": checked["counts"],
        "unresolved": [{"path": path, "reason": reason} for path, reason in issues],
    }
