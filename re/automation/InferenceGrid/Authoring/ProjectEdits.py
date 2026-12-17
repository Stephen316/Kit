# SPDX-License-Identifier: MIT
"""Reconcile discovery offsets with the retained operation reader."""
from hashlib import sha256
from pathlib import Path
import struct
import sys


def ProjectDraft(row, saves, sources):
    if row["recipe"] != "draft-neutral" or row["status"] != "needs_independent_counterexample":
        return
    candidates = {(m["timeline_index"],m["offset"]) for m in row["numeric_matches"]
                  if m["parameter"]=="angle_deg" and m["transform"]=="radians"}
    if len(candidates) < 2:
        return
    # The retained worker imports its adjacent ReplayRetained module as a script.
    previous = sys.path[:]
    try:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from InferenceGrid.Authoring.OperationFields import Inputs
    finally:
        sys.path[:] = previous
    from convert.adapters.solidworks import SldprtArchive
    archives = {sha256(raw).hexdigest():raw for raw in sources.values()}
    observed = {}
    try:
        for role, pin in sorted(row["sources"].items()):
            source = archives[pin]
            result = Inputs(source)
            field = result["values"]["D1"]
            if result["signature"]["native_type"] != "Draft" or field["unit"] != "rad":
                raise ValueError("unexpected operation signature")
            stream = SldprtArchive.from_bytes(source).streams[field["stream"]]
            exact = struct.pack("<d",field["value"])
            matches = []
            for index,offset in sorted(candidates):
                owner,_,raw = saves[role][1][index]
                if owner != result["owner"] or raw[offset:offset+8] != exact:
                    continue
                start = stream.find(raw)
                if start < 0 or stream.find(raw,start+1) >= 0:
                    continue
                if start + offset == field["offset"]:
                    matches.append((index,offset))
            choice, = matches
            observed[role] = choice
        agreed, = set(observed.values())
    except (ValueError, KeyError, TypeError, IndexError, struct.error):
        row["operation_projection"] = dict(status="held",reason="retained D1 projection unavailable or inconsistent")
        return
    row["operation_projection"] = dict(status="matched",parameter="angle_deg",transform="radians",
        field="D1",location=agreed,saves=len(observed),qualified=False)
