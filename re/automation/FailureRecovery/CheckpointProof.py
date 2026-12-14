# SPDX-License-Identifier: MIT
from hashlib import sha256
from pathlib import Path
from re import fullmatch

from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import CatalogueCheckpoints, file_pin, owned_path
from Records import digest, read_record


def CheckpointProof(root, records, selected, canonical):
    metadata = selected.get("desktop_checkpoint")
    if metadata is None:
        return None
    if (not isinstance(metadata, dict) or set(metadata) != {"sha256", "reused"}
        or type(metadata["reused"]) is not bool
        or not isinstance(metadata["sha256"], str)
        or fullmatch("[0-9a-f]{64}", metadata["sha256"]) is None):
        raise ValueError("native checkpoint provenance has an invalid typed reference")
    root = Path(root).resolve(strict=True)
    producers = []
    source_pins = {item["path"]: item["sha256"] for item in records["source_pins"]}
    for name in ("re/automation/CaptureTools/Catalogue/SolidWorks/DesktopCheckpoints.py",
                 "re/automation/ApplicationWorkers/ApplicationProtocol.py",
                 "re/automation/InferenceGrid/Authoring/SolidBatchWorker.py"):
        source = root / name
        pin = sha256(source.read_bytes()).hexdigest()
        if source_pins.get(name) != pin:
            raise ValueError("native checkpoint producer differs from captured source pins")
        producers.append({"path": name, "sha256": pin})
    directory = Path(canonical["archives"][0]["path"]).parent.parent.resolve(strict=True)
    capture = directory.parent
    run = capture.parents[2]
    relative = capture.relative_to(run)
    if relative.parts[0] != "NativeAttempts" or len(relative.parts) != 3 or capture.name != "Capture":
        raise ValueError("native checkpoint capture is outside its owned attempt")
    namespace = owned_path(run, "NativeCheckpoints")
    matches = list(namespace.glob("*/" + metadata["sha256"] + ".json"))
    if len(matches) != 1:
        raise ValueError("native checkpoint provenance requires one retained checkpoint record")
    checkpoint = owned_path(run, matches[0].relative_to(run))
    raw = checkpoint.read_bytes()
    record = read_record(checkpoint)
    fields = {"schema", "binding_sha256", "capture", "group_manifest", "files", "stock_control_sha256", "outcomes", "exhausted"}
    if (set(record) != fields or type(record["schema"]) is not int or record["schema"] != 1
        or digest(record) != metadata["sha256"] or record["binding_sha256"] != checkpoint.parent.name
        or record["capture"] != relative.as_posix() or record["exhausted"] is not None
        or Path(record["group_manifest"]).name != record["group_manifest"]):
        raise ValueError("native checkpoint record schema digest or capture binding differs")
    host_path = owned_path(run, "SolidWorksHost.json")
    host = read_record(host_path)
    binaries = {name: file_pin(Path(host[name]).resolve(strict=True)) for name in ("executable", "interop_assembly")}
    binding = {"execution": records["execution"], "source_pins_sha256": digest(records["source_pins"]),
               "host_sha256": digest(host), "native_binaries_sha256": binaries}
    if digest(binding) != record["binding_sha256"]:
        raise ValueError("native checkpoint execution source or host binding differs")
    control_name = "re/solidworks/examples/.SLDPRT/example.SLDPRT"
    control_pin = file_pin(root / control_name)
    controls = {Path(item["path"]) for lifetime in canonical["native_lifetimes"]
                for item in lifetime["retained_documents"]
                if Path(item["path"]).as_posix().endswith("/" + control_name)}
    if (len(controls) != 1 or source_pins.get(control_name) != control_pin
        or record["stock_control_sha256"] != control_pin or file_pin(next(iter(controls))) != control_pin):
        raise ValueError("native checkpoint stock control provenance differs")
    reader = object.__new__(CatalogueCheckpoints)
    reader.run = run
    reader.binding = binding
    reader.stock = next(iter(controls))
    allowed = {digest(item["case"]) for item in records["cases"].values()}
    manifest = owned_path(capture, record["group_manifest"])
    current, reports = reader._inspect(capture, manifest, allowed, None)
    case_pin = digest(canonical["case"])
    if current != record or record["outcomes"].get(case_pin, "missing") is not None or reports.get(case_pin) != canonical:
        raise ValueError("native checkpoint files controls or canonical outcomes differ")
    return {"schema": 1, "checkpoint": metadata, "checkpoint_path": str(checkpoint),
            "checkpoint_raw_sha256": sha256(raw).hexdigest(), "checkpoint_record": record,
            "producer_source_pins": producers, "binding": binding,
            "host_path": str(host_path), "host_file_sha256": file_pin(host_path),
            "canonical_case_sha256": case_pin, "canonical_report_sha256": digest(canonical)}
