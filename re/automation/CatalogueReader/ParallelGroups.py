from HostResources import host_resources
from Sessions import read_bounded, write_private
from Supervisor import read_config


def configure_groups(config_path, workers, maximum, reserve=None):
    if workers == 1:
        return
    config = read_config(config_path)
    registry = read_bounded(config["registry"], 16 * 1024 * 1024)
    entry = registry["runners"]["inference.rescan"]
    host = host_resources()
    reserved = config["reserved_memory_mib"] if reserve is None else reserve
    per_reader = entry["max_memory_mib"]
    memory_slots = max(0, host["available_memory_bytes"] - reserved * 1048576) // (per_reader * 1048576)
    width = min(maximum, workers, max(1, host["logical_cpus"] - config["reserved_cpus"]), max(1, memory_slots))
    if width == 1:
        for key in ("group_protocol", "group_limit_bytes", "group_peak_memory_mib", "group_max_members"):
            entry.pop(key, None)
    else:
        entry["argv"].extend(("--parallel-members", str(width)))
        entry["threads"] = width
        entry["max_memory_mib"] = per_reader * width
        entry["initial_peak_memory_mib"] = per_reader * width
        entry["group_peak_memory_mib"] = per_reader * width
        entry["group_max_members"] = width
        value = read_bounded(config_path)
        value["pools"][entry["pool"]]["max_sessions"] = max(1, workers // width)
        write_private(config_path, value)
    write_private(config["registry"], registry)
