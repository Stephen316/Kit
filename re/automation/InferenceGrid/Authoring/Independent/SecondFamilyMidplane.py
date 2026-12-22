# SPDX-License-Identifier: MIT
"""Bounded source-owned midplane boss end mode and driving depth candidate."""

from BossMidplaneDepth import Extract
from OperationFields import Require
from UpToPlaneEnd import GENERATION, STREAM


def observe(raw):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Container.Format import KitResolvedStream
    from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
    from convert.adapters.solidworks.Core.Native import DecodeNative

    archive = SldprtArchive.from_bytes(raw)
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported archive generation")
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), archive.require(STREAM),
                         Display=ParseDisplay(archive.get(KInformationStream)))
    candidates = [op for op in model.operations if op.kind == "join"]
    Require(len(candidates) == 1, "requires exactly one join operation")
    result = Extract(raw, candidates[0].object_id)
    return {"end_condition": result["end_condition"],
            "depth_m": result["total_depth"]["metres"],
            "end_provenance": result["end_mode_provenance"],
            "depth_provenance": result["total_depth"]["provenance"]}
