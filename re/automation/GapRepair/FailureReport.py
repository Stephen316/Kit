import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

from CatalogueReplay import json_bytes


@contextmanager
def evidence_stream(destination):
    output = NamedTemporaryFile(dir=destination.parent, delete=False)
    temporary = Path(output.name)
    try:
        with output:
            yield output
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def write_evidence(destination, value):
    with evidence_stream(destination) as stream:
        stream.write(json_bytes(value))


def publish_failures(destination, ordered):
    preview = None
    count = 0
    with evidence_stream(destination) as stream:
        for key, group in ordered:
            for case, members in sorted(group["cases"].items()):
                for member in sorted(members, key=lambda item: (item["file"], item["sha256"])):
                    for failure in member["failures"]:
                        row = {"case": case, "file": member["file"], "source_sha256": member["sha256"],
                               "group": key, **failure}
                        encoded = json_bytes(row)
                        stream.write(encoded)
                        count += 1
                        if preview is None and len(encoded) <= 8192:
                            preview = row
    return {"failure_report": str(destination), "observations": count, "first_failure": preview}
