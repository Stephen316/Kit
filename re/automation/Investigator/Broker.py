from Investigator.Actions import validate
from Investigator.Privacy import check_public
import os
import subprocess


class Broker:
    def __init__(self, sources, evidence, native, verification, loader=None, progress=None, repairs=None):
        self.sources, self.evidence, self.native, self.verification = sources, evidence, native, verification
        self.loader = loader
        self.progress = progress
        self.repairs = repairs

    def execute(self, decision):
        result = self.dispatch(decision)
        return self.repairs.acquired(decision["action"], result) if self.repairs else result

    def dispatch(self, decision):
        validate(decision)
        action = decision["action"]
        name, args = action["tool"], action["arguments"]
        if name == "repair_requests":
            return self.repairs.pending()
        if name == "retry_repair":
            return self.repairs.retry(**args)
        if name == "replay_rejection":
            return self.repairs.replay_rejection(**args)
        if name == "progress_history":
            return self.progress.page(**args)
        if name == "stop":
            return check_public({"status": "stopped", **args})
        if name == "loader_capability":
            if self.loader is not None:
                return self.loader.capability()
            try:
                result = subprocess.run(["npx.cmd" if os.name == "nt" else "npx", "--offline", "rea-agents@6.7.0", "--version"],
                                        capture_output=True, timeout=30, text=True)
                cli = "available" if result.returncode == 0 and "6.7.0" in result.stdout else "unavailable"
            except (OSError, subprocess.SubprocessError):
                cli = "unavailable"
            return {"status": "capability_unavailable", "capability": "rea_loader_analysis",
                    "cli": cli, "requested_cli_version": "6.7.0",
                    "reason": "investigator lacks a target-bound loader adapter and authenticated loader evidence; correlation cannot confirm format rules"}
        if name == "loader_query":
            if self.loader is None:
                return {"status": "capability_unavailable", "capability": "bound_loader_queries"}
            return self.loader.query(**args)
        if name in ("loader_follow", "loader_field_summary"):
            if self.loader is None:
                return {"status": "capability_unavailable", "reason": "retained_operator_binding_missing"}
            method = self.loader.follow if name == "loader_follow" else self.loader.field_summary
            return check_public(method(**args))
        methods = {
            "overview": self.evidence.overview, "search_source": self.sources.search,
            "read_source": self.sources.read, "failure_groups": self.evidence.failures,
            "stream_inventory": self.evidence.inventory, "correlate": self.evidence.correlate,
            "native_recipes": self.native.recipes, "capture": self.native.start,
            "capture_status": self.native.status, "wait_capture": self.native.wait,
            "resume_capture": self.native.resume,
            "stage_edit": self.sources.edit, "create_note": self.sources.create_note,
            "verify": self.verification.verify, "publish": self.verification.publish,
        }
        return check_public(methods[name](**args))
