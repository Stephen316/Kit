"""Prepare and verify the source-only concentric native witness."""

import argparse
from hashlib import file_digest, sha256
from json import dumps, loads
from math import isclose, pi
from pathlib import Path
from runpy import run_path
from subprocess import check_output
import sys

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
BASE = "81669d72aaf919e3950f9ab47a0a5bda9162117f"
CATALOGUE = Path("re/automation/CaptureTools/Catalogue/SolidWorks")
CAPTURE = Path("re/automation/CaptureTools/SolidWorksAuthoring/SolidWorksCapture.cs")
STOCK = Path("re/solidworks/examples/.SLDPRT/example.SLDPRT")
PHASES = ("concentric-author", "concentric-edit", "concentric-reopen")
DRIVERS = ("inner_radius_mm", "outer_radius_mm", "depth_mm")
GOOD = {"errors": 0, "warnings": 0}
sys.path.insert(0, str(ROOT / "re/automation"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def encode(row):
    return (dumps(row, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def read(path):
    return loads(path.read_bytes())


def normalized(data):
    return data.decode().replace("\r\n", "\n")


def replace(text, old, new):
    require(text.count(old) == 1, "concentric overlay requires a unique pinned source seam")
    return text.replace(old, new)


def git(*args):
    return check_output(["git", *args], cwd=ROOT)


def stock_request():
    return read(HERE / "AcceptanceObligations.json")


def request(case):
    frozen = read(HERE / "ConcentricCases.json")
    require(frozen["schema"]=="kit.research.solidworks.concentric-sources.v1",
            "concentric frozen schema differs")
    row, = (r for r in frozen["cases"] if r["id"] == case)
    expected_geometry = read(HERE / "GeometryControlObligations.json")
    intent, = (r for r in expected_geometry["additional_observation_requests"] if r["id"] == case)
    inputs = {key: intent["inputs"][key] for key in (*DRIVERS[:2], "center_xy_mm")}
    inputs["depth_mm"] = intent["inputs"]["height_mm"]
    require(inputs == row["inputs"] and row["baseline"] == expected(inputs),
            "concentric request differs from the frozen intent")
    for driver in DRIVERS:
        require(row["edit_expectations"][driver] == expected({**inputs, driver: row["edits"][driver]}),
                "concentric edit differs from its analytic expectation")
    return row


def expected(inputs):
    r, outer, h = (inputs[name] for name in DRIVERS)
    x, y = inputs["center_xy_mm"]
    area = pi * (outer**2 - r**2)
    return {
        "cross_section_mm2": area,
        "volume_mm3": area * h,
        "surface_area_mm2": 2 * area + 2 * pi * (outer+r) * h,
        "centroid_mm": [x, y, h/2],
    }


def overlay():
    paths = [CAPTURE, STOCK, Path("re/automation/PairSpecs.json"), Path("re/automation/FeatureRecipeSpecs.json")]
    names = git("ls-tree", "-r", "--name-only", BASE, "--", CATALOGUE.as_posix()).decode().splitlines()
    paths.extend(Path(name) for name in names if Path(name).suffix in {".cs", ".ps1", ".py"})
    content = {p.as_posix(): git("cat-file", "blob", f"{BASE}:{p.as_posix()}") for p in paths}
    require(digest(content[STOCK.as_posix()]) == stock_request()["stock_bracket"]["sha256"],
            "concentric overlay has the wrong stock bracket")
    launcher = (CATALOGUE / "RunSolidWorks.ps1").as_posix()
    script = normalized(content[launcher])
    script = replace(script, "'annular-restore', 'annular-reopen')]",
                     "'annular-restore', 'annular-reopen', 'concentric-author', 'concentric-edit', 'concentric-reopen')]")
    anchor = 'if ($Annular) { [SolidWorksCapture]::CheckAnnularConfiguration($CaseFile) }'
    script = replace(script, anchor, """$Concentric = $Phase -in @('concentric-author', 'concentric-edit', 'concentric-reopen')
if ($Concentric -and ($Batch -or $QueueDirectory)) { throw 'Concentric capture requires a dedicated owned phase.' }
if ($Concentric) { [SolidWorksCapture]::CheckConcentricCase($CaseFile) }
elseif ($Annular) { [SolidWorksCapture]::CheckAnnularConfiguration($CaseFile) }""")
    content[launcher] = script.encode()
    configured = (CATALOGUE / "ConfiguredCapture.cs").as_posix()
    route = '        if(phase=="annular-restore" || phase=="annular-reopen") {'
    content[configured] = replace(normalized(content[configured]), route, """        if(phase=="concentric-author" || phase=="concentric-edit" || phase=="concentric-reopen") {
            RunConcentricConfigured(application as ISldWorks,repo,output,configuration,phase);
            return;
        }
""" + route).encode()
    content[(CATALOGUE / "Programs/ConcentricCapture.cs").as_posix()] = normalized((HERE / "ConcentricCapture.cs").read_bytes()).encode()
    return content


def prepare(dest, row):
    files = overlay()
    revision = git("rev-parse", "HEAD").decode().strip()
    witness = HERE.relative_to(ROOT)
    for name in ("ConcentricCapture.cs", "ConcentricCollector.py", "ConcentricCases.json",
                 "AcceptanceObligations.json", "GeometryControlObligations.json"):
        relative = (witness / name).as_posix()
        require(normalized(git("cat-file", "blob", f"{revision}:{relative}"))
                == normalized((HERE / name).read_bytes()),
                f"concentric source differs from its checkout revision: {name}")
    require(len(str(dest / "Capture/edit-outer_radius_mm.SLDPRT").encode("utf-16-le")) // 2 < 260,
            "concentric native capture path exceeds the application path limit")
    dest.mkdir()
    for name, raw in files.items():
        path = dest / "Overlay" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    (dest / "ConfiguredCase.json").write_bytes(encode(row))
    manifest = {"schema": "kit.research.solidworks.concentric-packet.v1",
                "source_revision": revision, "overlay_base": BASE, "case": row["id"],
                "split": row["split"], "case_sha256": digest(encode(row)),
                "overlay_sha256": {name: digest(raw) for name, raw in sorted(files.items())},
                "phases": list(PHASES),
                "application": stock_request()["application"]}
    (dest / "Packet.json").write_bytes(encode(manifest))
    return manifest


def check_packet(dest):
    manifest = read(dest / "Packet.json")
    row = request(manifest["case"])
    require(manifest["schema"] == "kit.research.solidworks.concentric-packet.v1"
            and manifest["source_revision"] == git("rev-parse", "HEAD").decode().strip()
            and manifest["overlay_base"] == BASE and manifest["split"] == row["split"]
            and manifest["application"] == stock_request()["application"]
            and manifest["phases"] == list(PHASES)
            and (dest / "ConfiguredCase.json").read_bytes() == encode(row)
            and manifest["case_sha256"] == digest(encode(row)), "concentric packet identity differs")
    files = overlay()
    actual = {file.relative_to(dest / "Overlay").as_posix(): digest(file.read_bytes())
              for file in (dest / "Overlay").rglob("*") if file.is_file()}
    require(actual == manifest["overlay_sha256"] == {p: digest(data) for p, data in files.items()},
            "concentric overlay changed or has additional files")
    return manifest, row


def close_to(a, b):
    return isclose(a, b, rel_tol=1e-8, abs_tol=1e-6)


def vector(actual, target):
    return all(close_to(a,b) for a,b in zip(actual,target,strict=True))


def measure(reading, inputs, expectations):
    require(reading["body_count"] == 1 and close_to(reading["volume_mm3"], expectations["volume_mm3"])
            and close_to(reading["surface_area_mm2"], expectations["surface_area_mm2"])
            and vector(reading["center_of_mass_mm"], expectations["centroid_mm"]),
            "concentric native mass or surface area differs")
    sketch, = reading["sketches"]
    require(sketch["name"] == "ConcentricProfile" and sketch["support_type"] == 4
            and sketch["support_name"] == "Front Plane" and sketch["fully_defined"] is True
            and sketch["region_count"] > 0
            and close_to(sketch["section_area_mm2"], expectations["cross_section_mm2"]),
            "concentric profile, support or annular region differs")
    require("ConcentricProfile" in reading["boss_parents"], "blind boss lacks its native sketch parent")
    boss, = (node for node in reading["feature_tree"] if node["name"] == "ConcentricBoss")
    require(all(node["error_code"] == 0 and not node["warning"] and not node["suppressed"]
                for node in reading["feature_tree"]) and boss["type"] == "Extrusion"
            and close_to(boss["operation"]["depth_m"] * 1000, inputs["depth_mm"])
            and boss["operation"]["end_condition"] == 0 and not boss["operation"]["reverse_direction"]
            and not boss["operation"]["both_directions"], "concentric boss is not a healthy one-sided blind extrusion")
    circles = sorted(sketch["entities"], key=lambda item: item["radius_mm"])
    inner, outer = circles
    ids = {DRIVERS[0]: inner["id"], DRIVERS[1]: outer["id"]}
    require(inner["id"] != outer["id"] and all(
        not circle["construction"] and vector(circle["center_world_mm"], [*inputs["center_xy_mm"],0])
        and close_to(circle["radius_mm"], inputs[name])
        for circle,name in zip(circles,DRIVERS[:2],strict=True)), "concentric profiles do not own both actual arcs")
    bindings = {r["role"]:r for r in reading["display_bindings"]}
    require(len(reading["display_bindings"]) == 3 and set(bindings)==set(DRIVERS),
            "concentric observation lacks the complete display roster")
    unresolved = []
    for role, binding in bindings.items():
        owner = "ConcentricBoss" if role == "depth_mm" else "ConcentricProfile"
        require(binding["full_name"].split("@")[:2] == [role,owner] and binding["driven_state"]==2
                and close_to(binding["value_mm"],inputs[role]),"concentric native driver differs")
        if role in ids:
            visible_ids = [entry for entry in binding["attached_segment_ids"] if entry is not None]
            require(not visible_ids or visible_ids == [ids[role]], "visible radial annotation attaches to wrong arc")
            if not visible_ids or binding["text_world_mm"] is None:
                unresolved.append(role)
    return ids, unresolved


def verify_native(dest, manifest, row):
    run = dest / "Capture"
    owners, phases = {}, {}
    for phase in PHASES:
        evidence = read(run / (phase+".json"))
        owner = read(run / (phase+"-owner.json"))
        native = read(run / (phase+"-native.json"))
        require(evidence["schema"] == "kit.research.solidworks.concentric-phase.v1"
                and evidence["phase"] == owner["phase"] == native["phase"] == phase
                and evidence["pid"] == owner["pid"] == native["pid"]
                and evidence["configuration_sha256"] == manifest["case_sha256"]
                and evidence["application_version"] == manifest["application"]["revision"]
                and evidence["binary_version"] == manifest["application"]["build"]
                and owner["owned_process_exit_observed"] is True and owner["forced_owned_cleanup"] is False
                and native["initial_documents"] == 0 and native["background_control"] is True
                and native["normal_exit_requested"] is True and native["cleanup_errors"] == [] and "failure" not in native,
                "concentric native phase lacks exact build, custody or clean process exit")
        owners[phase], phases[phase] = owner, evidence
    require(len({o["pid"] for o in owners.values()})==3 and
            [o["created"] for o in owners.values()]==sorted({o["created"] for o in owners.values()}),
            "concentric native phases reuse a process or lack ordered creation times")
    author, edits, reopen = phases.values()
    require(edits["author_sha256"] == digest((run / (PHASES[0]+".json")).read_bytes())
            and reopen["author_sha256"] == edits["author_sha256"]
            and reopen["edit_sha256"] == digest((run / (PHASES[1]+".json")).read_bytes()),
            "concentric phase receipt hash chain differs")
    bracket = stock_request()["stock_bracket"]
    for stock in (author["healthy_control_before"],reopen["healthy_control_after"]):
        require(stock["native_sha256"] == bracket["sha256"] and stock["open_status"] == GOOD
                and stock["body_count"] == bracket["body_count"]
                and close_to(stock["volume_mm3"],bracket["volume_mm3"])
                and vector(stock["center_of_mass_mm"],bracket["center_mm"]), "concentric stock bracket differs")
    archives = {}
    diagnostics = set()
    def saved(receipt, name):
        path = run / name
        raw = path.read_bytes()
        require(not path.is_symlink() and path.resolve().parent == run
                and receipt == {"file":name,"size_bytes":len(raw),"sha256":digest(raw),
                                 "save_warnings":0,"save_errors":0} and len(raw)>0,
                "concentric saved archive differs from native receipt")
        archives[name] = {"size_bytes":len(raw),"sha256":digest(raw)}

    def model(reading, inputs, expected_geometry):
        ids, missing = measure(reading,inputs,expected_geometry)
        diagnostics.update(missing)
        return ids

    def lifecycle(reading, inputs, expected_geometry):
        require(reading["open_status"]==GOOD,"concentric reopened archive has native diagnostics")
        for stage in ("as_opened", "rebuilt"):
            model(reading[stage], inputs, expected_geometry)

    baseline_ids = model(author["baseline"],row["inputs"],row["baseline"])
    order = [DRIVERS[1],DRIVERS[0]] if row["insertion_order"]=="outer-first" else list(DRIVERS[:2])
    require(author["created_circle_ids"] == [{"role":name,"id":baseline_ids[name]} for name in order]
            and len(author["applied_radial_dimensions"]) == 2
            and {applied["role"]:applied["segment_id"] for applied in author["applied_radial_dimensions"]} == baseline_ids
            and all(a["dimension_full_name"].split("@")[0] == a["role"]
                    and a["original_dimension_full_name"] for a in author["applied_radial_dimensions"]),
            "concentric authored selection trace differs from measured arc IDs")
    saved(author["saved"],"baseline.SLDPRT")
    lifecycle(edits["baseline"],row["inputs"],row["baseline"])
    require([entry["parameter"] for entry in edits["edits"]]==list(DRIVERS)
            and set(reopen["reopened"])=={"unchanged-rebuilt.SLDPRT","final-restored.SLDPRT",
                                         *(f"edit-{p}.SLDPRT" for p in DRIVERS)},
            "concentric evidence lacks a driver or fresh reopen")
    for entry in edits["edits"]:
        driver = entry["parameter"]
        target = row["edits"][driver]
        require(entry["edit_status"] == entry["restore_status"] == 0
                and close_to(entry["value_mm"],target),"concentric edit or restore reports a native error")
        changed = {**row["inputs"],driver:target}
        name = f"edit-{driver}.SLDPRT"
        saved(entry["saved"],name)
        model(entry["edited"],changed,row["edit_expectations"][driver])
        model(entry["restored"],row["inputs"],row["baseline"])
        lifecycle(reopen["reopened"][name],changed,row["edit_expectations"][driver])
    saved(edits["unchanged_saved"],"unchanged-rebuilt.SLDPRT")
    lifecycle(reopen["reopened"]["unchanged-rebuilt.SLDPRT"],row["inputs"],row["baseline"])
    saved(edits["final_saved"],"final-restored.SLDPRT")
    model(edits["final_restored"],row["inputs"],row["baseline"])
    lifecycle(reopen["reopened"]["final-restored.SLDPRT"],row["inputs"],row["baseline"])
    receipts = {name:digest((run / name).read_bytes()) for phase in PHASES
                for name in (phase+".json",phase+"-owner.json",phase+"-native.json")}
    return {"case":row["id"],"split":row["split"],"packet_sha256":digest((dest/"Packet.json").read_bytes()),
            "archives":archives,"receipts":receipts,"owned_processes":owners,
            "unresolved_annotation_projection":sorted(diagnostics),"kit_writer_evaluated":False}


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    subs = parser.add_subparsers(dest="action",required=True)
    for name in ("prepare","check","collect","verify"):
        command = subs.add_parser(name)
        command.add_argument("directory",type=Path)
        if name == "prepare":
            command.add_argument("--case",required=True)
        if name == "collect":
            command.add_argument("--host",type=Path,required=True)
    args = parser.parse_args()
    dest = args.directory.resolve()
    require(not dest.is_relative_to(ROOT),"concentric private evidence must stay outside the source checkout")
    if args.action == "prepare":
        print(encode(prepare(dest,request(args.case))).decode(),end="")
        return
    manifest,row = check_packet(dest)
    if args.action == "check":
        print(encode(manifest).decode(),end="")
        return
    if args.action == "collect":
        host = read(args.host)
        require(host.get("verification_mode") == "fresh_process" and "routine_queue" not in host,
                "concentric collection requires a fresh-process native host")
        host = {key:value for key,value in host.items() if key != "verification_mode"}
        image = Path(host["executable"])
        require(image.is_absolute(), "concentric native executable must be absolute")
        with image.open("rb") as stream:
            require(file_digest(stream,"sha256").hexdigest()==manifest["application"]["image_sha256"],
                    "concentric native executable differs from the frozen build")
        (dest / "Capture").mkdir()
        phase_entry = dest / "Overlay" / CATALOGUE / "RunSolidPhase.py"
        run_phase = run_path(str(phase_entry))["RunSolidPhase"]
        for phase in PHASES:
            check_packet(dest)
            run_phase(dest/"ConfiguredCase.json",dest/"Capture",host,phase)
    print(encode(verify_native(dest,manifest,row)).decode(),end="")


if __name__ == "__main__":
    main()
