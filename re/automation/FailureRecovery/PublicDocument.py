# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256


def PublicDocument(content, application):
    from convert import open_document

    source_format = {"solidworks": "solidworks.sldprt", "fusion": "fusion.f3d"}[
        application
    ]
    results = []
    for _ in range(2):
        try:
            neutral = open_document(
                content,
                source_format=source_format,
                strict=application == "solidworks",
                include_brep=False,
                include_tessellation=False,
            ).to_json(indent=None)
        except (ValueError, TypeError, RuntimeError, NotImplementedError) as error:
            results.append(
                {"error_type": type(error).__name__, "reason": str(error)[:2048]}
            )
        else:
            results.append({"neutral": neutral})
    if results[0] != results[1]:
        return {
            "status": "nonrepeatable",
            "deterministic": False,
            "reason": "public reader result differed on its independent repeat",
        }, None
    value = results[0]
    if "error_type" in value:
        return {
            "status": "unsupported",
            "deterministic": True,
            "two_read_attempts": 2,
            **value,
        }, None
    neutral = value["neutral"]
    return {
        "status": "parsed",
        "deterministic": True,
        "two_read_attempts": 2,
        "neutral_sha256": sha256(neutral.encode()).hexdigest(),
    }, neutral
