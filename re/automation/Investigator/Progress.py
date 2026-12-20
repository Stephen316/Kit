from pathlib import Path
import re

from Investigator.Actions import validate
from Investigator.Privacy import check_public
from Investigator.Storage import digest, encoded, git, read


def compact(value, limit, depth=0):
    if limit < 32 or depth > 8:
        return None
    if len(encoded(value)) <= limit:
        return value
    if isinstance(value, str):
        return value.encode()[:limit // 2].decode(errors="ignore")
    if isinstance(value, dict):
        result = {}
        keys = sorted(value, key=lambda key: (key not in {"status", "reason", "confidence", "candidates", "hypotheses"}, key))
        for key in keys:
            remaining = limit - len(encoded(result)) - len(encoded(key)) - 8
            if remaining < 32:
                break
            result[key] = compact(value[key], remaining, depth + 1)
        return result
    if isinstance(value, list):
        result = []
        for item in value:
            remaining = limit - len(encoded(result)) - 4
            if remaining < 32:
                break
            result.append(compact(item, remaining, depth + 1))
        return result
    return value


def preview(value, limit=4096):
    return {"sha256": digest(value), "bytes": len(encoded(value)), "projection": compact(value, limit),
            "truncated": len(encoded(value)) > limit}


def bounded_row(row):
    value = dict(row)
    if len(encoded(value)) > 12288:
        value["result"] = {"bounded_projection": preview(row["result"], 8000)}
    if len(encoded(value)) > 16384:
        value = {key: row[key] for key in ("scope", "decision", "applicability") if key in row}
        value["bounded_projection"] = preview(row, 6000)
    return check_public(value)


def lineage(directory, prior):
    configurations = {}
    visiting = set()

    def visit(manifest):
        scope = manifest["configuration_sha256"]
        if not re.fullmatch("[0-9a-f]{64}", scope) or digest(manifest["configuration"]) != scope:
            raise ValueError("historical manifest identity is invalid")
        if scope in visiting:
            raise ValueError("historical manifest cycle")
        if scope in configurations:
            return
        visiting.add(scope)
        for parent in manifest.get("prior_scopes", []):
            if not isinstance(parent, str) or not re.fullmatch("[0-9a-f]{64}", parent):
                raise ValueError("historical scope identity is invalid")
            saved = read(directory / "Upgrades" / (parent + ".Manifest.json"))
            if saved["configuration_sha256"] != parent:
                raise ValueError("historical manifest scope mismatch")
            visit(saved)
        visiting.remove(scope)
        configurations[scope] = manifest["configuration"]

    if prior:
        visit(prior)
    return configurations


class Progress:
    def __init__(self, shared, scopes, configurations, spec, root):
        self.rows = []
        self.spec, self.root = spec, root
        self.owned = []
        for path in sorted((Path(spec["directory"]) / "Native").glob("*/State.json")):
            state = read(path)
            self.owned.append(check_public({"capture_id": state["handle"], "status": state["status"],
                **{key: state.get(key) for key in ("feature", "quantity", "values", "mode")}}))
        for scope in dict.fromkeys(scopes):
            if not isinstance(scope, str) or not re.fullmatch("[0-9a-f]{64}", scope):
                raise ValueError("historical decision scope is invalid")
            previous = configurations[scope]
            for entry in sorted((Path(shared) / "Investigator" / scope).glob("Decision*")):
                if not (entry / "Response.json").is_file() or not (entry / "ToolResult.json").is_file():
                    continue
                response = check_public(validate(read(entry / "Response.json", 1024 * 1024)))
                result = check_public(read(entry / "ToolResult.json"))
                captures = (read(entry / "Input.json").get("context", {}).get("owned_native_captures")
                            if (entry / "Input.json").is_file() else None)
                self.rows.append(check_public({"scope": scope, "decision": entry.name,
                    "reason": response["reason"], "action": response["action"], "result": result,
                    "applicability": self.applicability(previous, response["action"], result, captures)}))

    def applicability(self, previous, action, result, captures=None):
        tool = action["tool"]
        if tool == "read_source":
            path = action["arguments"]["path"]
            if ".." not in Path(path).parts and not Path(path).is_absolute():
                target = self.root / path
                if target.resolve().is_relative_to(self.root.resolve()) and target.is_file() and result.get("sha256") == digest(target.read_bytes()):
                    return "same_source_bytes"
            return "source_changed_or_unpinned"
        if tool in {"correlate", "failure_groups", "stream_inventory"}:
            old_tree = git(self.root, "rev-parse", previous["controller_revision"] + ":src/convert/adapters/solidworks")
            new_tree = git(self.root, "rev-parse", self.spec["controller_revision"] + ":src/convert/adapters/solidworks")
            changed = git(self.root, "diff", "--name-only", previous["controller_revision"], self.spec["controller_revision"], "--",
                "re/automation/PatternControls.py",
                "re/automation/Investigator/Evidence.py", "re/automation/Investigator/NativeDepth.py", "re/automation/CatalogueReplay.py",
                "re/automation/GapRepair", ":(glob)re/automation/Inference*.py")
            if old_tree == new_tree and not changed and captures == self.owned and all(previous.get(key) == self.spec.get(key) for key in ("catalogues", "native_revision", "host_sha256", "repairs")):
                return "same_pinned_evidence_and_decoder"
            return "evidence_or_decoder_changed_or_unpinned"
        if tool in {"capture", "capture_status", "wait_capture", "native_recipes"}:
            fields = ("native_root", "native_revision", "host", "host_sha256")
            changed = git(self.root, "diff", "--name-only", previous["controller_revision"], self.spec["controller_revision"], "--",
                "re/automation/PatternControls.py",
                "re/automation/Investigator/Native.py", "re/automation/Investigator/NativeWorker.py",
                "re/automation/CaptureTools", "re/automation/InferenceGrid")
            if changed or captures != self.owned or any(previous.get(key) != self.spec.get(key) for key in fields):
                return "native_capability_changed_or_unpinned"
            if result.get("status") == "capability_unavailable":
                host = self.spec.get("host")
                current = ("native_host" if host is None else
                    "native_host_identity_changed" if self.spec.get("host_sha256") is not None and digest(Path(host).read_bytes()) != self.spec["host_sha256"] else
                    "independent_native_host" if read(Path(host)).get("verification_mode") != "fresh_process" else None)
                if current != result.get("capability"):
                    return "native_capability_changed_or_unpinned"
            return "same_native_capability"
        if tool in {"loader_query", "loader_follow", "loader_field_summary"}:
            if previous.get("loader") == self.spec.get("loader"):
                return "same_loader_binding"
            return "loader_binding_changed"
        return "historical_only_revalidate_current_capability_or_proposal"

    def index(self):
        grouped = {}
        for row in self.rows:
            key = digest([row["action"], row["result"], row["applicability"]])
            if key not in grouped:
                grouped[key] = {"first": {"scope": row["scope"], "decision": row["decision"]},
                    "action": row["action"], "result": preview(row["result"], 1200),
                    "applicability": row["applicability"], "completed_receipts": 0}
            grouped[key]["completed_receipts"] += 1
        rows = list(grouped.values())
        selected = []
        for row in rows:
            if len(encoded(selected + [row])) > 65536:
                break
            selected.append(row)
        return check_public({"completed_receipts": len(self.rows), "distinct_results": len(rows),
            "entries": selected, "omitted_entries": len(rows) - len(selected),
            "pages": (len(self.rows) + 3) // 4, "page_tool": "progress_history",
            "meaning": "completed tool receipts only; applicability is input identity, not verification or CAD acceptance"})

    def page(self, page):
        start = page * 4
        rows = []
        for row in self.rows[start:start + 4]:
            rows.append(bounded_row(row))
        return check_public({"rows": rows, "page": page, "total_receipts": len(self.rows),
                            "next_page": page + 1 if start + 4 < len(self.rows) else None})

    def repeats(self, effective_catalogues):
        counts = {}
        for row in self.rows:
            if row["applicability"] not in {"same_source_bytes", "same_pinned_evidence_and_decoder", "same_loader_binding", "same_native_capability"}:
                continue
            key = digest([row["action"], {}, effective_catalogues])
            counts[key] = counts.get(key, 0) + 1
        return counts

    def failure_streak(self):
        count = 0
        for row in reversed(self.rows):
            if row["action"]["tool"] == "stop":
                continue
            if row["result"].get("status") not in {"tool_error", "capability_unavailable"}:
                break
            if row["applicability"] not in {"same_source_bytes", "same_pinned_evidence_and_decoder", "same_loader_binding", "same_native_capability"}:
                break
            count += 1
        return count
