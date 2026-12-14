import hashlib
import hmac
import json
import os
import re
import stat
import subprocess
import sys
import shutil
from pathlib import Path

from Investigator.Privacy import check_public
from Investigator.Storage import digest, git, read, record
from InferenceInputs import read_file


QUERIES = ("read-object", "read-class", "serialize", "resolved-features")
UNKNOWNS = ["field_semantics_unproven", "runtime_path_untraced", "defined_inventory_only",
            "rea_database_ephemeral", "cad_acceptance_unmeasured"]


def local(path):
    value = Path(path)
    if not value.is_absolute() or ".." in value.parts or str(value).startswith(("\\\\", "//")):
        raise ValueError("loader paths must be absolute local operator inputs")
    for ancestor in (value, *value.parents):
        if os.path.lexists(ancestor):
            details = ancestor.lstat()
            if stat.S_ISLNK(details.st_mode) or getattr(details, "st_file_attributes", 0) & 0x400:
                raise ValueError("loader paths cannot contain links or reparse points")
    return value


def private(path, directory=False):
    value = local(path)
    if not value.exists() or value.is_dir() != directory:
        raise ValueError("loader private input kind is invalid")
    if any((parent / ".git").exists() for parent in (value, *value.parents)):
        raise ValueError("loader private artifacts must stay outside repository checkouts")
    return value


class Loader:
    def __init__(self, spec, directory):
        from Investigator.Retained import Retained

        self.retained = Retained(spec['retained']) if isinstance(spec, dict) and 'retained' in spec else None
        if self.retained is not None:
            spec = {key: value for key, value in spec.items() if key != 'retained'}
        self.spec, self.directory = spec, directory
        if spec is not None:
            if (not isinstance(spec, dict) or set(spec) != {"root", "revision", "binding", "binding_sha256"}
                    or not re.fullmatch("[0-9a-f]{40}", spec["revision"])
                    or not re.fullmatch("[0-9a-f]{64}", spec["binding_sha256"])):
                raise ValueError("loader operator binding has invalid fields")
            self.root = local(spec["root"])
            self.binding = local(spec["binding"])
            self.check()

    def check(self):
        if self.retained is not None:
            self.retained.check()
        if self.spec is None:
            return
        if git(self.root, "rev-parse", "HEAD") != self.spec["revision"]:
            raise ValueError("loader adapter revision changed")
        if git(self.root, "status", "--porcelain", "--untracked-files=no", "--", "re/automation/LoaderEvidence"):
            raise ValueError("loader adapter source changed")
        for name in ("Query.py", "Identity.py"):
            git(self.root, "cat-file", "-e", self.spec["revision"] + ":re/automation/LoaderEvidence/" + name)
        if digest(read_file(self.binding, 1024 * 1024)) != self.spec["binding_sha256"]:
            raise ValueError("loader binding changed")
        binding = read(private(str(self.binding)), 1024 * 1024)
        fields = {"schema", "target", "target_sha256", "target_version", "node", "node_sha256", "store",
                  "rea", "rea_sha256", "ghidra", "ghidra_sha256", "java", "java_sha256", "dependencies_sha256"}
        if (not isinstance(binding, dict) or set(binding) != fields or type(binding["schema"]) is not int
                or binding["schema"] != 1 or not isinstance(binding["target_version"], str)
                or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+", binding["target_version"])):
            raise ValueError("invalid operator loader binding structure")
        for field in ("target_sha256", "node_sha256", "rea_sha256", "ghidra_sha256", "java_sha256", "dependencies_sha256"):
            if not isinstance(binding[field], str) or not re.fullmatch("[0-9a-f]{64}", binding[field]):
                raise ValueError("invalid operator loader identity digest")
        for name in ("target", "node"):
            target = private(binding[name])
            if digest(read_file(target, 256 * 1024 * 1024)) != binding[name + "_sha256"]:
                raise ValueError("operator loader executable identity changed")
        for name in ("store", "rea", "ghidra", "java"):
            private(binding[name], directory=True)
        key = read_file(private(str(Path(binding["store"]) / "Receipt.key")), 32)
        if len(key) != 32:
            raise ValueError("operator loader receipt key has invalid length")

    def capability(self):
        self.check()
        if self.retained is not None:
            return self.retained.capability()
        return {"status": "static_loader_available" if self.spec is not None else "capability_unavailable",
                "queries": list(QUERIES) if self.spec is not None else [],
                "field_tracing": "unavailable", "field_semantics": "unproven",
                "native_acceptance": "not_established"}

    def executor(self):
        self.check()
        folder = local(str(self.directory.resolve() / "LoaderExecutors" / self.spec["revision"]))
        folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        if set(item.name for item in folder.iterdir()) - {"Query.py", "Identity.py"}:
            raise ValueError("loader executor contains unowned imports")
        for name in ("Query.py", "Identity.py"):
            executable = "C:/Program Files/Git/cmd/git.exe" if os.name == "nt" else shutil.which("git")
            expected = subprocess.check_output([executable, "-C", str(self.root), "show",
                self.spec["revision"] + ":re/automation/LoaderEvidence/" + name], timeout=120)
            target = local(str(folder / name))
            if target.exists():
                if target.read_bytes() != expected:
                    raise ValueError("immutable loader executor changed")
            else:
                with target.open("xb") as output:
                    output.write(expected)
        return folder

    def authenticate(self, receipt, query):
        self.check()
        binding = read(self.binding, 1024 * 1024)
        store = local(binding["store"])
        key = read_file(local(str(store / "Receipt.key")), 32)
        if len(key) != 32 or not isinstance(receipt, dict) or set(receipt) != {"payload", "hmac_sha256"}:
            raise ValueError("invalid loader authentication envelope")
        payload = receipt["payload"]
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()
        if not isinstance(receipt["hmac_sha256"], str) or not hmac.compare_digest(
                hmac.new(key, canonical, hashlib.sha256).hexdigest(), receipt["hmac_sha256"]):
            raise ValueError("loader receipt authentication failed")
        required = {"schema", "status", "query", "run_id", "binding_sha256", "target_sha256", "target_version",
                    "rea_version", "ghidra_version", "evidence_id", "match_count", "addresses", "raw_result_sha256",
                    "snapshot_sha256", "unknowns"}
        if (set(payload) != required or type(payload["schema"]) is not int or payload["schema"] != 1
                or payload["status"] != "static_query_observed" or payload["query"] != query
                or payload["binding_sha256"] != self.spec["binding_sha256"]
                or payload["target_sha256"] != binding["target_sha256"]
                or payload["target_version"] != binding["target_version"]
                or payload["rea_version"] != "6.7.0" or payload["ghidra_version"] != "12.1.2"
                or payload["unknowns"] != UNKNOWNS):
            raise ValueError("loader receipt identity or limitations changed")
        for field in ("target_sha256", "raw_result_sha256", "snapshot_sha256"):
            if not isinstance(payload[field], str) or not re.fullmatch("[0-9a-f]{64}", payload[field]):
                raise ValueError("invalid loader artifact digest")
        if (not isinstance(payload["run_id"], str) or not re.fullmatch("Query[0-9a-f]{32}", payload["run_id"])
                or not isinstance(payload["evidence_id"], str) or not re.fullmatch("ev_[0-9a-f]{64}", payload["evidence_id"])):
            raise ValueError("invalid loader evidence handle")
        addresses = payload["addresses"]
        if (not isinstance(addresses, list) or type(payload["match_count"]) is not int
                or payload["match_count"] != len(addresses) or len(addresses) > 512
                or any(not isinstance(item, str) or not re.fullmatch("0x[0-9a-f]{1,16}", item) for item in addresses)):
            raise ValueError("invalid loader address projection")
        run = local(str(store / payload["run_id"]))
        for name, field in (("Result.local.json", "raw_result_sha256"), ("Snapshot.local.json", "snapshot_sha256")):
            if digest(read_file(local(str(run / name)), 64 * 1024 * 1024)) != payload[field]:
                raise ValueError("loader evidence artifact changed")
        return check_public(payload)

    def query(self, query):
        if query not in QUERIES:
            raise ValueError("unsupported fixed loader query")
        if self.retained is not None:
            self.check()
            return {"status": "capability_unavailable", "reason": "original_combined_analysis_budget_exhausted", "actions": 24, "action_limit": 24}
        if self.spec is None:
            return self.capability()
        executor = self.executor()
        import secrets

        invocation = local(str(self.directory.resolve() / "LoaderReceipts" / secrets.token_hex(16)))
        invocation.mkdir(parents=True, mode=0o700)
        command = [sys.executable, "-I", "-S", "-B", "-c",
                   "import sys; sys.path.insert(0,sys.argv.pop(1)); from Query import main; raise SystemExit(main())",
                   str(executor), "--binding", str(self.binding), "--binding-sha256", self.spec["binding_sha256"], "--query", query]
        with (invocation / "Response.local.json").open("xb") as output, (invocation / "Error.local.txt").open("xb") as error:
            process = subprocess.run(command, cwd=invocation, stdin=subprocess.DEVNULL, stdout=output, stderr=error,
                                     timeout=1000, check=False)
        self.check()
        if process.returncode:
            raise ValueError("bound loader process refused its query")
        payload = self.authenticate(read(invocation / "Response.local.json", 1024 * 1024), query)
        record(invocation / "Verified.json", payload)
        return payload

    def follow(self, handle, relation):
        return self.retained.action('loader_follow', handle, relation=relation) if self.retained else {
            'status': 'capability_unavailable', 'reason': 'retained_operator_binding_missing'}

    def field_summary(self, handle, facet):
        return self.retained.action('loader_field_summary', handle, facet=facet) if self.retained else {
            'status': 'capability_unavailable', 'reason': 'retained_operator_binding_missing'}
