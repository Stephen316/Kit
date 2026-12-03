from hashlib import sha256
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def pinned(reference):
    path = Path(reference["path"]).resolve()
    require(digest(path) == reference["sha256"], f"hash changed: {path.name}")
    return path


def child(parent, name):
    require(name not in ("", ".", "..") and "/" not in name and "\\" not in name,
            f"unsafe evidence path: {name!r}")
    path = parent / name
    require(path.resolve().is_relative_to(parent.resolve()) and not path.is_symlink(),
            f"evidence path escapes its folder: {name!r}")
    return path


def invocation_digest(script, mode, case, stage, build, exe_sha, input_sha, expected, probe):
    task = {"case": case, "stage": stage, "build": build, "sha256": input_sha, "expected": expected}
    if probe is not None:
        task.update(probe=probe, probe_name=probe["parameter_name"])
    suffix = ("\nfrom pathlib import Path\nfrom NativeAcceptance.ProcessState import Executable\n"
              f"assert sha256(Path(Executable()).read_bytes()).hexdigest() == {exe_sha!r}\n")
    if mode == "numeric":
        suffix += ("from ctypes import WinDLL, byref, wintypes\n"
                   "kernel = WinDLL('kernel32', use_last_error=True)\n"
                   "kernel.GetCurrentProcess.restype = wintypes.HANDLE\n"
                   "kernel.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (wintypes.LPFILETIME,) * 4\n"
                   "times = [wintypes.FILETIME() for _ in range(4)]\n"
                   "assert kernel.GetProcessTimes(kernel.GetCurrentProcess(), *(byref(value) for value in times))\n")
    suffix += f"result = run_stage(app, work, json.loads({json.dumps(task, allow_nan=False)!r}))\n"
    if mode == "numeric":
        suffix += "result['process_creation_filetime'] = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime\n"
    return sha256((script + suffix).encode()).hexdigest()


def raw_stage(path, case_name, stage_name, build, exe_sha, input_sha, scripts, seen):
    dispatch_path = path / "Dispatch.json"
    transport_path = path / "Transport.json"
    dispatch = read(dispatch_path)
    transport = read(transport_path)
    record_path = path / "NativeStage.json"
    record = read(record_path)
    require(dispatch["case"] == record["case"] == case_name, "stage case differs")
    require(dispatch["stage"] == record["stage"] == stage_name, "stage name differs")
    require(dispatch["input_sha256"] == record["input_sha256"] == input_sha,
            "stage input hash differs")
    require(dispatch["fusion_executable_sha256"] == exe_sha, "Fusion executable differs")
    script_sha = dispatch["stage_script_sha256"]
    require(script_sha in scripts, "submitted stage script hash differs")
    mode, stage_source = scripts[script_sha]
    require(record["application_build"] == build, "Fusion build differs")
    require(transport["status"] == transport["result_status"] == "completed",
            "native transport remains incomplete")
    require(transport["measurement_status"] == record["status"] == "passed",
            f"native stage failed: {record.get('failed_operation', 'unknown operation')}")
    require(transport["fresh"] is True, "stage did not attest a fresh Fusion process")
    pid = record["pid"]
    require(type(pid) is int and pid > 0 and pid == transport["pid"], "invalid stage pid")
    job = dispatch["job"]
    birth = transport.get("process_creation_filetime")
    require(transport.get("job", job) == job and job not in seen["jobs"], "native job reused or unbound")
    if mode == "numeric":
        require(type(birth) is int and birth > 116444736000000000 and
                type(dispatch.get("submitted_utc_ns")) is int,
                "resumed stage lacks a process creation or dispatch time")
    else:
        require(birth is None, "original invocation unexpectedly claims a process creation time")
    dispatch_time = dispatch.get("submitted_utc_ns", dispatch_path.stat().st_mtime_ns)
    result_time = record_path.stat().st_mtime_ns
    require(type(dispatch_time) is int and 0 < dispatch_time < result_time,
            "native stage submission did not precede its retained result")
    history = seen["pids"].setdefault(pid, [])
    for previous_birth, previous_result in history:
        if birth is not None and previous_birth is not None:
            require(birth != previous_birth, "native stage reused a process lifetime")
        else:
            require(birth is not None or previous_birth is not None, "native stage reused an unbound pid")
            numeric_birth = birth if birth is not None else previous_birth
            legacy_end = previous_result if birth is not None else result_time
            require((numeric_birth - 116444736000000000) * 100 > legacy_end,
                    "recycled pid cannot be separated from an original process")
    history.append((birth, result_time))
    seen["jobs"].add(job)
    for label in ("documents_before", "documents_after"):
        require(type(record[label]) is int and record[label] == 0,
                f"stage {label} is not zero")
    require(not any(record.get(label) for label in
                    ("failed_operation", "traceback", "load_errors", "rebuild_errors", "cleanup_error")),
            "stage recorded errors")
    artifacts = {}
    for item in transport["artifacts"]:
        name = item["name"]
        require(name not in artifacts, f"duplicate transported artifact: {name}")
        file = child(path, name)
        require(file.stat().st_size == item["size"] and digest(file) == item["sha256"],
                f"transported bytes differ: {name}")
        artifacts[name] = item["sha256"]
    require(artifacts["NativeStage.json"] == transport["raw_sha256"],
            "native raw stage hash differs")
    require(artifacts == {"NativeStage.json": transport["raw_sha256"], **record["archives"]},
            "saved archive list differs from transport")
    return record, {"pid": pid, "job": job, "raw_sha256": transport["raw_sha256"],
                    "input_sha256": input_sha, "stage_script_sha256": script_sha,
                    "stage_source_sha256": stage_source, "submitted_utc_ns": dispatch_time,
                    "result_retained_utc_ns": result_time, "process_creation_filetime": birth,
                    "dispatch_sha256": digest(dispatch_path), "transport_sha256": digest(transport_path)}
