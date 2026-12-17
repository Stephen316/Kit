# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256

from CaseEvidence import ControlTokens
from OperationFields import Require
from ReplayRetained import Object, ReadBundle, Result, SourceKey
from Records import digest


# unhealthy or non-solid training observations are still consumed evidence
def TrainingTokens(row, checkpoints):
    from convert.adapters.solidworks import SldprtArchive

    run, identity, sample, history = row
    result = Result(run / "Store", history["jobs"][0], "capture.catalogue.solidworks.batch")
    records = result["result"]["records"]
    proof = records["cases"][identity]
    key = digest(proof["case"])
    Require(identity == "solidworks:" + key[:16]
            and sample["case"] == dict(proof["case"], id=key[:16]), "training case changed")
    role = proof["bundle_artifact"]
    descriptor = result["output_artifacts"][role]
    raw = Object(run / "Store", descriptor["sha256"], 256 * 1024 * 1024)
    Require(len(raw) == descriptor["size_bytes"] and proof["archives"] == records["bundles"][role],
            "training bundle changed")
    sources = ReadBundle(raw, proof["archives"])
    tokens = {*ControlTokens(sample["case"]), "source:" + digest(list(SourceKey(row))),
              *("checkpoint:" + p for p in checkpoints.get(key, []))}
    for source in sources.values():
        tokens.add("archive:" + sha256(source).hexdigest())
        streams = SldprtArchive.from_bytes(source).streams
        if "Contents/Config-0-ResolvedFeatures" in streams:
            tokens.add("resolved:" + sha256(streams["Contents/Config-0-ResolvedFeatures"]).hexdigest())
    return sorted(tokens)
