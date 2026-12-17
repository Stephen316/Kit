import hashlib
import json
import pathlib
import sqlite3
import sys

from PassingSuccessor import SelectBases
from PatchPassingGuard import PatchPassingGuard

directory = pathlib.Path(sys.argv[1]).resolve()
directory.mkdir()
run = directory / "Cohort"
(run / "Store/objects").mkdir(parents=True)
database = sqlite3.connect(run / "Store/ledger.sqlite3")
database.execute(
    "CREATE TABLE jobs (id TEXT, kind TEXT, state TEXT, result TEXT, definition TEXT)"
)


def store(value):
    raw = json.dumps(value).encode()
    pin = hashlib.sha256(raw).hexdigest()
    path = run / "Store/objects" / pin[:2] / pin
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(raw)
    return pin


cases = []
for recipe in (
    "revolve-two-direction",
    "revolve-midplane",
    "revolve-thin",
    "revolve-cut",
    "unmeasured",
):
    for index in range(4):
        case = dict(case=dict(recipe=recipe, parameters=dict(width_mm=index)))
        if recipe == "revolve-midplane" and index == 0:
            case["native_rejection"] = "written edit differs"
        cases.append(case)
report = store(dict(cases=cases))
result = store(dict(output_artifacts=dict(report=dict(sha256=report))))
database.execute(
    "INSERT INTO jobs VALUES (?,?,?,?,?)",
    (
        "batch",
        "capture.catalogue.solidworks.batch",
        "completed",
        result,
        json.dumps(dict(tool_version="source-a")),
    ),
)
database.commit()
database.close()
entries = [dict(run=str(run))]
bases = [
    dict(case=dict(recipe=recipe))
    for recipe in (
        "revolve-two-direction",
        "revolve-midplane",
        "revolve-thin",
        "revolve-cut",
        "P05",
        "unknown",
    )
]
selected, receipt = SelectBases(bases, entries, "source-a")
assert [item["case"]["recipe"] for item in selected] == ["revolve-two-direction"]
assert receipt["variants"]["revolve-midplane"]["rejected"] == 1
assert receipt["variants"]["revolve-thin"]["eligible"] is False
assert SelectBases(bases, entries + entries, "source-a")[1] == receipt
try:
    SelectBases(bases, entries, "source-b")
except ValueError:
    pass
else:
    raise AssertionError("cross-source observations admitted")
path = run / "Store/objects" / report[:2] / report
path.write_text("{}")
try:
    SelectBases(bases, entries, "source-a")
except ValueError:
    pass
else:
    raise AssertionError("tampered report admitted")
path.write_text(json.dumps(dict(cases=cases)))
baseline = (
    pathlib.Path(sys.argv[2]).read_bytes()
    if len(sys.argv) > 2
    else b"""from ParallelHost import ParallelHost
def prepare_next(total_completed):
    mode='discovery'
    default=BuildAuthorPlan({'solidworks':catalogue},pin,ModeValue=mode)
    bases=[sample for sample in default['samples'].values() if sample['case']['recipe'] not in ('P05','revolve-cut')]
    host_policy.select(free_memory_bytes=free_bytes,budget=deployment['memory_admission'])
    entry.update(sealed=True,memory_admission=host_policy.last_admission)
def launch(entry):
    LaunchMemory(entry,state,memory*1024,deployment['memory_admission'],time.time())
"""
)
patched = PatchPassingGuard(baseline, hashlib.sha256(baseline).hexdigest())
assert b"SelectBases(bases,entries,pin)" in patched
assert b"host_policy.select(free_memory_bytes=free_bytes" in patched
assert (
    b"entry.update(sealed=True,memory_admission=host_policy.last_admission,passing_selection="
    in patched
)
assert b"LaunchMemory(entry,state,memory*1024" in patched
if len(sys.argv) == 2:
    import ast
    import types

    namespace = dict(
        catalogue={},
        pin="source-a",
        mode="discovery",
        entries=entries,
        free_bytes=0,
        deployment=dict(memory_admission={}),
        entry={},
        host_policy=types.SimpleNamespace(
            select=lambda **kwargs: None, last_admission={}
        ),
        SelectBases=SelectBases,
        BuildAuthorPlan=lambda catalogue, source, ModeValue: dict(
            samples={
                "sample": dict(
                    case=dict(
                        recipe=(
                            "revolve-two-direction"
                            if ModeValue == "qualification"
                            else "unknown"
                        )
                    )
                )
            }
        ),
    )
    function = next(
        node
        for node in ast.parse(patched).body
        if isinstance(node, ast.FunctionDef) and node.name == "prepare_next"
    )
    exec(
        compile(
            ast.Module(body=[function], type_ignores=[]), "<synthetic guard>", "exec"
        ),
        namespace,
    )
    namespace["prepare_next"](0)
    assert namespace["entry"]["passing_selection"]["mode"] == "qualification"
try:
    PatchPassingGuard(baseline + b"\n", hashlib.sha256(baseline).hexdigest())
except ValueError:
    pass
else:
    raise AssertionError("changed guard admitted")
print(
    "passed content-addressed completed evidence selection source isolation tamper refusal and exact guard integration"
)
