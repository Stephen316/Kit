import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src"), str(ROOT / "Cli")]

from Investigator.Loader import Loader
from Investigator.Storage import digest, git, read, record
from Investigator.Verify import publication_base


ADAPTER = '''import argparse,hashlib,hmac,json,uuid
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--binding');p.add_argument('--binding-sha256');p.add_argument('--query')
a=p.parse_args();b=json.loads(Path(a.binding).read_text());store=Path(b['store'])
run=store/('Query'+uuid.uuid4().hex);run.mkdir()
raw=run/'Result.local.json';raw.write_bytes(b'{"fixture":true}')
snap=run/'Snapshot.local.json';snap.write_bytes(b'{"fixture_snapshot":true}')
h=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
value={'schema':1,'status':'static_query_observed','query':a.query,'run_id':run.name,
'binding_sha256':a.binding_sha256,'target_sha256':b['target_sha256'],'target_version':b['target_version'],
'rea_version':'6.7.0','ghidra_version':'12.1.2','evidence_id':'ev_'+'b'*64,'match_count':1,'addresses':['0x1234'],
'raw_result_sha256':h(raw),'snapshot_sha256':h(snap),'unknowns':['field_semantics_unproven','runtime_path_untraced',
'defined_inventory_only','rea_database_ephemeral','cad_acceptance_unmeasured']}
key=(store/'Receipt.key').read_bytes()
signed=hmac.new(key,json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode(),hashlib.sha256).hexdigest()
print(json.dumps({'payload':value,'hmac_sha256':signed}))
'''
ADAPTER = "def main():\n" + "\n".join("    " + line for line in ADAPTER.splitlines()) + "\n    return 0\n"


def child(args):
    profile = read(args.profile)
    loader = Loader(profile["loader"], Path(profile["directory"]))
    if args.operation == "publication-base":
        value = {"base": publication_base(Path(profile["loader"]["root"]), profile["loader"]["revision"])}
    elif args.operation == "query":
        value = loader.query(args.query)
    else:
        value = loader.authenticate(read(args.receipt), args.query)
    print(json.dumps(value))


def exercise(directory):
    directory.mkdir(parents=True, exist_ok=False)
    adapter = directory / "Adapter"
    source = adapter / "re/automation/LoaderEvidence"
    source.mkdir(parents=True)
    (source / "Query.py").write_text(ADAPTER)
    (source / "Identity.py").write_text("Fixture = True\n")
    git(adapter, "init", "-q")
    git(adapter, "add", ".")
    git(adapter, "-c", "user.name=Process", "-c", "user.email=process@example.invalid", "commit", "-qm", "fixture")
    git(adapter, "branch", "-M", "fixture-controller-integration")
    revision = git(adapter, "rev-parse", "HEAD")
    remote = directory / "Remote.git"
    git(directory, "init", "--bare", "-q", str(remote))
    git(adapter, "remote", "add", "origin", str(remote))
    store = directory / "Store"
    store.mkdir()
    (store / "Receipt.key").write_bytes(b"k" * 32)
    target = store / "FixtureTarget.bin"
    target.write_bytes(b"independently authored protocol fixture target")
    node = store / "FixtureNode.bin"
    node.write_bytes(b"independently authored protocol fixture executable")
    binding = store / "Binding.json"
    bound = {"schema": 1, "store": str(store), "target": str(target), "target_sha256": digest(target.read_bytes()),
             "node": str(node), "node_sha256": digest(node.read_bytes()), "target_version": "1.0.0.0",
             "dependencies_sha256": "a" * 64}
    for name in ("rea", "ghidra", "java"):
        tool = store / name
        tool.mkdir()
        bound[name], bound[name + "_sha256"] = str(tool), "a" * 64
    record(binding, bound)
    spec = {"root": str(adapter), "revision": revision, "binding": str(binding), "binding_sha256": digest(binding.read_bytes())}
    profile = directory / "Profile.json"
    record(profile, {"loader": spec, "directory": str(directory / "Host")})
    command = [sys.executable, "-B", str(Path(__file__).resolve()), "--profile", str(profile)]
    outcomes = []

    def invoke(operation="query", expected=0, query="read-object", receipt=None):
        args = [*command, "--operation", operation, "--query", query]
        if receipt is not None:
            args += ["--receipt", str(receipt)]
        result = subprocess.run(args, capture_output=True, text=True, timeout=120)
        if result.returncode != expected:
            record(directory / "UnexpectedProcess.json", {"stdout": result.stdout, "stderr": result.stderr, "code": result.returncode})
            raise RuntimeError("loader process boundary returned unexpected status: " + result.stdout[-500:] + result.stderr[-1000:])
        return json.loads(result.stdout)

    value = invoke()
    if value["status"] != "static_query_observed" or str(directory) in json.dumps(value):
        raise RuntimeError("host did not produce the authenticated public projection")
    outcomes.append("isolated_adapter_process_and_authenticated_public_projection")
    host = Path(read(profile)["directory"])
    response = next(host.glob("LoaderReceipts/*/Response.local.json"))
    envelope = read(response)
    probes = directory / "Probes"
    probes.mkdir()
    forged = probes / "Forged.json"
    changed = read(response)
    changed["payload"]["addresses"] = ["0x9999"]
    record(forged, changed)
    invoke("authenticate", 2, receipt=forged)
    outcomes.append("forged_receipt_refused_across_process")
    run = store / envelope["payload"]["run_id"]
    for name in ("Result.local.json", "Snapshot.local.json"):
        path = run / name
        retained = path.read_bytes()
        try:
            path.write_bytes(retained + b"\n")
            invoke("authenticate", 2, receipt=response)
        finally:
            path.write_bytes(retained)
        outcomes.append(name + "_tamper_refused")
    invoke(expected=2, query="../shell")
    outcomes.append("non_enum_query_refused")
    original = read(profile)
    for field in ("revision", "binding_sha256"):
        changed = read(profile)
        changed["loader"][field] = "0" * len(changed["loader"][field])
        record(profile, changed)
        invoke(expected=2)
        record(profile, original)
        outcomes.append("stale_" + field + "_refused")
    executor = next(host.glob("LoaderExecutors/*/Query.py"))
    retained = executor.read_bytes()
    try:
        executor.write_bytes(retained + b"\n")
        invoke(expected=2)
    finally:
        executor.write_bytes(retained)
    outcomes.append("exported_source_drift_refused")
    value = invoke(query="read-class")
    if value["query"] != "read-class":
        raise RuntimeError("followup query was not bound to its request")
    invoke("authenticate", receipt=response)
    outcomes.append("immutable_prior_evidence_valid_after_followup")
    invoke("publication-base", 2)
    outcomes.append("unpublished_controller_branch_refused")
    git(adapter, "push", "--no-verify", "--quiet", "origin", "fixture-controller-integration")
    if invoke("publication-base")["base"] != "fixture-controller-integration":
        raise RuntimeError("repair publication ignored the published integration branch")
    outcomes.append("exact_published_integration_branch_selected")
    tree = git(adapter, "rev-parse", "HEAD^{tree}")
    newer = git(remote, "-c", "user.name=Process", "-c", "user.email=process@example.invalid", "commit-tree", tree,
                "-p", revision, "-m", "remote fixture advance")
    git(remote, "update-ref", "refs/heads/fixture-controller-integration", newer)
    invoke("publication-base", 2)
    outcomes.append("changed_remote_controller_branch_refused")
    record(directory / "Proof.json", {"schema": 1, "status": "passed", "scenarios": outcomes,
           "provider": "protocol_fixture", "native_launches": 0, "model_calls": 0,
           "source_sha256": digest(Path(__file__).with_name("Loader.py").read_bytes())})
    print(json.dumps({"status": "passed", "scenarios": len(outcomes)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--query", default="read-object")
    parser.add_argument("--operation", choices=("query", "authenticate", "publication-base"))
    args = parser.parse_args()
    try:
        if args.directory is not None:
            exercise(args.directory.resolve())
        else:
            child(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "refused", "error_class": type(error).__name__}))
        raise SystemExit(2)
