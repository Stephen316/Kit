import sys
import time
import math

from AdaptiveCapacity import AdaptiveCapacity
from HostResources import group_memory, host_resources
from MemoryHistory import MemoryHistory
from Records import read_record
from Sessions import write_private


class ResourceBudget:
    def __init__(self, config, registry):
        self.reserved_cpus = config["reserved_cpus"]
        self.reserved_memory = config["reserved_memory_mib"] * 1048576
        self.registry = registry
        self.adaptive = AdaptiveCapacity(config["adaptive_limits"])
        self.windows_cpu = None
        if sys.platform == "win32" and config["adaptive_limits"]:
            from WindowsCpuLoad import WindowsCpuLoad

            self.windows_cpu = WindowsCpuLoad()
        self.history = MemoryHistory(config["state"] / "memory-history.json")
        self.recorded_sessions = {}
        self.group_histories = {size: MemoryHistory(config["state"] / f"group-memory-history-{size:02d}.json") for size in range(2, 21)}
        self.history_error = None
        self.host = None
        self.groups = {}
        self.host_groups = {}
        self.measured_at = None
        self.host_sample_monotonic = None
        self.next_host = 0
        self.stage_path = config["state"] / "StageAdmission.json"
        self.duration_path = config["state"] / "DurationHistory.json"
        self.durations = read_record(self.duration_path).get("samples", {}) if self.duration_path.exists() else {}
        if (not isinstance(self.durations, dict) or len(self.durations) > 64 or any(
                not isinstance(pool, str) or not isinstance(samples, list) or not 1 <= len(samples) <= 32
                or any(type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 86400 for value in samples)
                for pool, samples in self.durations.items())):
            raise ValueError("duration history exceeds its bounded measured samples")
        self.stage_queues = {}
        self.waiting_since = {}
        self.stage_decisions = {}

    def stage_weight(self, pool):
        native = any(entry["pool"] == pool and kind.startswith("capture.") for kind, entry in self.registry.runners.items())
        samples = self.durations.get(pool, [])
        expected = sum(samples) / len(samples) if samples else 120.0 if native else 5.0
        importance = 3.0 if native else 1.0
        return importance, expected, importance * math.sqrt(max(1.0, expected))

    def ordered_pools(self, pools, running, queues):
        self.stage_queues = queues
        now = time.monotonic()
        counts = {pool: sum(session.pool == pool for session in running.values()) for pool in pools}
        for pool in pools:
            if queues.get(pool, {}).get("queued", 0):
                self.waiting_since.setdefault(pool, now)
            else:
                self.waiting_since.pop(pool, None)
        def rank(pool):
            _, expected, weight = self.stage_weight(pool)
            age = now - self.waiting_since.get(pool, now)
            return (counts[pool] == 0, age >= max(5.0, expected), weight / (counts[pool] + 1), age)
        return [(pool, pools[pool]) for pool in sorted(pools, key=rank, reverse=True)]

    def admitted(self, pool):
        self.waiting_since[pool] = time.monotonic()

    def publish_stages(self):
        write_private(self.stage_path, {"schema": 1, "updated_at": time.time(),
            "policy": "importance times square root of observed duration; idle ready pools and ageing retain progress; unused capacity is lent",
            "queues": self.stage_queues, "admission": self.stage_decisions})

    def record(self, specification, session, outcome, stale, receipt, report):
        if session in self.recorded_sessions:
            return
        self.recorded_sessions[session] = None
        duration = receipt.get("duration_seconds")
        if stale is False and outcome == "completed" and type(duration) in (int, float) and math.isfinite(duration) and duration > 0:
            pool = self.registry.runners[specification["kind"]]["pool"]
            self.durations[pool] = [*self.durations.get(pool, []), min(duration, 86400.0)][-32:]
            write_private(self.duration_path, {"schema": 1, "samples": self.durations})
        if len(self.recorded_sessions) > 4096:
            del self.recorded_sessions[next(iter(self.recorded_sessions))]
        if stale is False:
            change = self.adaptive.finished(self.registry.runners[specification["kind"]]["pool"], session, outcome, receipt)
            if change is not None:
                report("adaptive_backoff", None, {"pool": self.registry.runners[specification["kind"]]["pool"], "job": specification["id"], "session": session, **change})
        kernel_oom = outcome == "retry" and receipt.get("stop_reason") is None and receipt.get("kernel_oom") is not None
        if stale is not False or (outcome != "completed" and not kernel_oom) or self.history_error is not None:
            return
        size = receipt.get("group_size", 1)
        entry = self.registry.runners[specification["kind"]]
        initial = entry["initial_peak_memory_mib" if size == 1 else "group_peak_memory_mib"] * 1048576
        try:
            history = self.history if size == 1 else self.group_histories[size]
            recorded = history.record_oom(specification, session, initial) if kernel_oom else history.record(specification, session, receipt)
        except (OSError, ValueError) as error:
            self.history_error = f"{type(error).__name__}: {error}"[:2048]
            report("memory_history_error", None, {"error": self.history_error, "learning_disabled_until_restart": True})
            return
        if recorded is not None:
            estimate = history.estimate(specification["kind"], specification["tool_version"], initial)
            if size > 1:
                estimate["estimate_bytes"] = max(initial, estimate["estimate_bytes"])
            report("memory_estimate", None, {"session": session, "job": specification["id"], "group_size": size, **recorded, **estimate})

    def refresh(self, running):
        now = time.monotonic()
        self.groups = group_memory({session.pid for session in running.values()})
        if now >= self.next_host:
            self.host = host_resources(self.windows_cpu)
            self.host_groups = dict(self.groups)
            self.measured_at = time.time()
            self.host_sample_monotonic = time.monotonic()
            self.next_host = now + 5

    def admission(self, pool, settings, running):
        entries = [entry for entry in self.registry.runners.values() if entry["pool"] == pool]
        threads = max(entry["threads"] for entry in entries)
        estimates = {
            kind: self.history.admission_estimate(kind, entry["initial_peak_memory_mib"] * 1048576)
            for kind, entry in self.registry.runners.items() if entry["pool"] == pool
        }
        estimate = max(estimates.values())
        used_cpus = 0
        pending_memory = 0
        count = 0
        for session in running.values():
            entry = self.registry.runners[session.spec["kind"]]
            used_cpus += entry["threads"]
            estimate_bytes = self.history.estimate(session.spec["kind"], session.spec["tool_version"], entry["initial_peak_memory_mib"] * 1048576)["estimate_bytes"]
            if hasattr(session, "members"):
                floor = entry["group_peak_memory_mib"] * 1048576
                estimate_bytes = max(floor, self.group_histories[len(session.members)].estimate(session.spec["kind"], session.spec["tool_version"], floor)["estimate_bytes"])
            expected_bytes = max(estimate_bytes, self.groups.get(session.pid, estimate_bytes))
            pending_memory += max(0, expected_bytes - self.host_groups.get(session.pid, 0))
            count += session.pool == pool
        protected_memory = protected_cpus = 0
        for peer, states in self.stage_queues.items():
            if peer == pool or not states.get("queued") or any(session.pool == peer for session in running.values()):
                continue
            peer_entries = [entry for entry in self.registry.runners.values() if entry["pool"] == peer]
            if peer_entries:
                protected_memory += max(entry["initial_peak_memory_mib"] for entry in peer_entries) * 1048576
                protected_cpus += max(entry["threads"] for entry in peer_entries)
        count_ready_peers = protected_cpus > 0
        if count == 0:
            protected_memory = protected_cpus = 0
        cpu_slots = max(0, self.host["logical_cpus"] - self.reserved_cpus - used_cpus - protected_cpus) // threads
        available = min(self.host["available_memory_bytes"], self.host.get("available_commit_bytes", self.host["available_memory_bytes"]))
        memory_slots = max(0, available - self.reserved_memory - pending_memory - protected_memory) // estimate
        limits = {"configured": settings["max_sessions"] - count, "cpu": cpu_slots, "memory": memory_slots}
        slots = min(limits.values())
        policy = self.adaptive.limit(pool, max(0, count + slots), self.host, self.reserved_memory, estimate)
        slots = min(slots, max(0, policy["active_limit"] - count))
        if policy["active_limit"] < policy["calculated_capacity"]:
            limits["adaptive"] = max(0, policy["active_limit"] - count)
        reason = "pool limit" if count >= settings["max_sessions"] else "cpu headroom" if cpu_slots == 0 else "memory headroom" if memory_slots == 0 else None
        if reason is None and count >= policy["active_limit"]:
            reason = "adaptive limit"
        importance, expected, weight = self.stage_weight(pool)
        self.stage_decisions[pool] = {"ready": self.stage_queues.get(pool, {}).get("queued", 0), "running": count,
            "blocked": sum(value for state, value in self.stage_queues.get(pool, {}).items() if state.startswith("waiting_") or state in {"failed", "rejected"}),
            "importance": importance, "expected_seconds": expected, "duration_samples": len(self.durations.get(pool, [])),
            "weight": weight, "estimated_session_bytes": estimate, "admitted_memory_bytes": count * estimate,
            "protected_peer_bytes": protected_memory, "eligible_peer_progress": count_ready_peers,
            "additional_sessions": max(0, slots), "reason": reason}
        self.publish_stages()
        return {"additional_sessions": max(0, slots), "running": count, "reason": reason, "threads_per_session": threads, "estimated_memory_bytes": estimate, "host_measured_at": self.measured_at, "host": self.host, "reserved_cpus": self.reserved_cpus, "reserved_memory_bytes": self.reserved_memory, "unreserved_memory_bytes": max(0, available - self.reserved_memory - pending_memory - protected_memory), "limiting_factors": [factor for factor, limit in limits.items() if limit == slots], "memory_estimate_bytes_by_kind": estimates, **policy}

    def group_candidates(self, pool, admission):
        candidates = {}
        for kind, entry in self.registry.runners.items():
            if entry["pool"] != pool or entry["group_protocol"] != 1:
                continue
            floor = entry["group_peak_memory_mib"] * 1048576
            members = entry["group_max_members"]
            estimate = max(
                [
                    floor,
                    *(
                        history.admission_estimate(kind, floor)
                        for size, history in self.group_histories.items()
                        if size <= members
                    ),
                ]
            )
            if estimate <= admission["unreserved_memory_bytes"]:
                limit = entry["group_limit_bytes"]
                candidates[kind] = (
                    limit
                    if members == 20
                    else {
                        "limit_bytes": limit,
                        "max_members": members,
                    }
                )
        return candidates
