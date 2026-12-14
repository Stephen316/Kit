from pathlib import Path

from Sessions import read_bounded, write_private


def native_arguments(directory, arguments):
    supplied = {value.partition("=")[0] for value in arguments}
    result = list(arguments)
    if not supplied.intersection({"--solidworks-host", "--native-config"}):
        source = Path.home() / ".kit/desktop/SolidWorksHost.json"
        if not source.is_file():
            raise ValueError("native programme requires ~/.kit/desktop/SolidWorksHost.json or --solidworks-host; use --offline for catalogue research")
        host = read_bounded(source, 65536)
        allowed = {"interop_assembly", "executable", "phase_seconds", "native_environment", "verification_mode"}
        if not isinstance(host, dict) or not {"interop_assembly", "executable"} <= set(host) or set(host) - allowed:
            raise ValueError("desktop SOLIDWORKS host requires installed executable and interop paths")
        for field in ("interop_assembly", "executable"):
            if not isinstance(host[field], str) or not Path(host[field]).is_absolute() or not Path(host[field]).is_file():
                raise ValueError("desktop SOLIDWORKS host paths must be absolute installed files")
        host["verification_mode"] = "fresh_process"
        destination = directory / "ProgrammeSolidWorksHost.json"
        write_private(destination, host)
        result.extend(("--solidworks-host", str(destination)))
    for option in ("--author-samples", "--native-ready"):
        if option not in supplied:
            result.append(option)
    for option, value in (("--capture-mode", "discovery"), ("--authoring-grid", "three-values"), ("--workers", "18")):
        if option not in supplied:
            result.extend((option, value))
    return result
