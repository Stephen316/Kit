"""Report training-only scalar locations to the reader repair pipeline."""
from hashlib import sha256
from pathlib import Path
import math
import re
import struct


def TrainingEvidence(reports, rows, fields):
    from convert.adapters.solidworks import SldprtArchive

    wanted = {name for name, result in fields.items()
              if result.get("reason") == "no reader scalar tracks the control"}
    if not wanted:
        return {}
    samples = []
    for role, report in reports.items():
        archives = {a["file"]: a for a in report["archives"]}
        for row in rows[role]:
            item = archives[row["file"]]
            raw = Path(item["path"]).read_bytes()
            if sha256(raw).hexdigest() != row["source"]:
                raise ValueError("archive changed during training contrast")
            streams = SldprtArchive.from_bytes(raw).Streams
            samples.append((role, row, {k: v for k, v in streams.items() if k.endswith("-ResolvedFeatures")}))
    contrasts = {}
    for name in sorted(wanted):
        if not name.endswith(("_mm", "_deg")):
            continue
        observations = []
        for role, row, streams in samples:
            value = row["truth"][name]
            if not math.isfinite(value) or value == 0:
                break
            native = value / 1000 if name.endswith("_mm") else math.radians(value)
            needle = struct.pack("<d", native)
            locations = {}
            for stream, data in streams.items():
                count = data.count(needle)
                if count != 1:
                    continue
                start = data.index(needle)
                classes = list(re.finditer(rb"(?:mo|sm)[A-Za-z0-9_]{2,64}_[cw]", data[max(0,start-4096):start]))
                nearby = [dict(label=m[0].decode("ascii"), distance=min(start,4096)-m.start())
                          for m in classes][-8:]
                locations[stream] = dict(offset=start, preceding_labels=nearby)
            observations.append(dict(role=role, file=row["file"], source=row["source"],
                                     measured=value, locations=locations))
        if len(observations) != len(samples) or len({o["measured"] for o in observations}) < 2:
            continue
        common = set.intersection(*(set(o["locations"]) for o in observations))
        if not common:
            continue
        for obs in observations:
            obs["locations"] = {k: obs["locations"][k] for k in sorted(common)}
        contrasts[name] = dict(status="training_hypothesis", encoding="float64-le",
                               native_unit="m" if name.endswith("_mm") else "rad",
                               observations=observations, publication=False)
    return contrasts
