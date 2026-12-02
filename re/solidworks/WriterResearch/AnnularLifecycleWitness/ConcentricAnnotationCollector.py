"""Prepare and verify a separately owned discovery annotation contrast."""

import argparse
from hashlib import file_digest
from pathlib import Path
from runpy import run_path
from subprocess import check_output

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "dd53f8a7c7dd5bf6174bb9b3ee9a5ce77b4b6ee3"
DISCOVERY = "same_solid_circle_extrusion"
PHASES = ("concentric-annotation-edit", "concentric-annotation-reopen")
DELTA = (2.5, -1.25, 0)
ROLE = "outer_radius_mm"


def git(*args):
    return check_output(["git", *args], cwd=ROOT)


def read_blob(name):
    relative = (HERE / name).relative_to(ROOT).as_posix()
    return git("cat-file", "blob", f"{BASE}:{relative}")


def published():
    origin = HERE / "ConcentricCollector.py"
    context = {"__file__": str(origin), "__name__": "published_concentric_collector"}
    exec(compile(read_blob(origin.name), str(origin), "exec"), context)
    for name in ("ConcentricCases.json", "AcceptanceObligations.json",
                 "GeometryControlObligations.json"):
        context["require"](context["normalized"](read_blob(name))
                           == context["normalized"]((HERE / name).read_bytes()),
                           f"published concentric dependency differs: {name}")
    return context


BASELINE = published()
require, read = BASELINE["require"], BASELINE["read"]
encode, digest = BASELINE["encode"], BASELINE["digest"]
replace = BASELINE["replace"]
CATALOGUE = BASELINE["CATALOGUE"]


def prior_overlay():
    content = BASELINE["overlay"]()
    member = (CATALOGUE / "Programs/ConcentricCapture.cs").as_posix()
    content[member] = BASELINE["normalized"](read_blob("ConcentricCapture.cs")).encode()
    return content


def overlay():
    content = BASELINE["overlay"]()
    launcher = (CATALOGUE / "RunSolidWorks.ps1").as_posix()
    script = BASELINE["normalized"](content[launcher])
    script = replace(script, "'concentric-edit', 'concentric-reopen')]",
                     "'concentric-edit', 'concentric-reopen', 'concentric-annotation-edit', 'concentric-annotation-reopen')]")
    anchor = 'if ($Concentric) { [SolidWorksCapture]::CheckConcentricCase($CaseFile) }'
    script = replace(script, anchor, """$ConcentricAnnotation = $Phase -in @('concentric-annotation-edit', 'concentric-annotation-reopen')
if ($ConcentricAnnotation -and ($Batch -or $QueueDirectory)) { throw 'Annotation contrast requires a dedicated owned phase.' }
if ($ConcentricAnnotation) { [SolidWorksCapture]::CheckAnnotationCase($CaseFile) }
elseif ($Concentric) { [SolidWorksCapture]::CheckConcentricCase($CaseFile) }""")
    content[launcher] = script.encode()
    configured = (CATALOGUE / "ConfiguredCapture.cs").as_posix()
    anchor = '        if(phase=="concentric-author" || phase=="concentric-edit" || phase=="concentric-reopen") {'
    content[configured] = replace(BASELINE["normalized"](content[configured]), anchor, """        if(phase=="concentric-annotation-edit" || phase=="concentric-annotation-reopen") {
            RunAnnotationConfigured(application as ISldWorks,repo,output,configuration,phase);
            return;
        }
""" + anchor).encode()
    source = HERE / "ConcentricAnnotationCapture.cs"
    content[(CATALOGUE / "Programs" / source.name).as_posix()] = BASELINE["normalized"](source.read_bytes()).encode()
    return content


def manifest_files(content):
    return {name: digest(raw) for name, raw in sorted(content.items())}


def prior_packet(path, pin):
    manifest_path = path / "Packet.json"
    require(digest(manifest_path.read_bytes()) == pin, "original discovery packet differs from the caller pin")
    manifest = read(manifest_path)
    row = BASELINE["request"](DISCOVERY)
    require(manifest["source_revision"] == BASE and manifest["overlay_base"] == BASELINE["BASE"]
            and manifest["schema"] == "kit.research.solidworks.concentric-packet.v1"
            and manifest["case"] == DISCOVERY and manifest["split"] == "discovery"
            and manifest["phases"] == list(BASELINE["PHASES"])
            and manifest["application"] == BASELINE["stock_request"]()["application"]
            and manifest["case_sha256"] == digest(encode(row))
            and (path / "ConfiguredCase.json").read_bytes() == encode(row)
            and manifest["overlay_sha256"] == manifest_files(prior_overlay()),
            "annotation input is not the published discovery packet and collector")
    folder = path / "Overlay"
    mounted = {file.relative_to(folder).as_posix(): digest(file.read_bytes())
               for file in folder.rglob("*") if file.is_file()}
    require(mounted == manifest["overlay_sha256"],"original discovery overlay changed after capture")
    result = BASELINE["verify_native"](path, manifest, row)
    source = path / "Capture/final-restored.SLDPRT"
    raw = source.read_bytes()
    source_pin = digest(raw)
    require(source_pin == result["archives"]["final-restored.SLDPRT"]["sha256"],
            "annotation discovery baseline differs after verification")
    return raw, {"prior_packet_sha256": pin, "prior_receipts": result["receipts"],
                 "prior_owned_processes": result["owned_processes"], "source_sha256": source_pin}


def assert_source(revision):
    for name in ("ConcentricAnnotationCapture.cs", "ConcentricAnnotationCollector.py", "ConcentricCapture.cs"):
        current = HERE / name
        relative = current.relative_to(ROOT).as_posix()
        require(BASELINE["normalized"](git("cat-file", "blob", f"{revision}:{relative}"))
                == BASELINE["normalized"](current.read_bytes()), "annotation collector source changed")


def write_overlay(path, content):
    path.mkdir()
    for name, content_bytes in content.items():
        dest = path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content_bytes)


def prepare(dest, prior, pin):
    revision = git("rev-parse", "HEAD").decode().strip()
    assert_source(revision)
    raw, custody = prior_packet(prior, pin)
    content = overlay()
    request = {"schema": "kit.research.solidworks.concentric-annotation.v1", "case": DISCOVERY,
               "role": ROLE, "delta_sketch_mm": list(DELTA), **custody}
    require(len(str(dest / "Capture/annotation-restored.SLDPRT").encode("utf-16-le")) // 2 < 260,
            "annotation capture path exceeds the native limit")
    dest.mkdir()
    write_overlay(dest / "Overlay", content)
    (dest / "Capture").mkdir()
    (dest / "Capture/discovery-source.SLDPRT").write_bytes(raw)
    (dest / "ConfiguredCase.json").write_bytes(encode(request))
    result = {"schema": "kit.research.solidworks.concentric-annotation-packet.v1",
              "source_revision": revision, "prior_source_revision": BASE,
              "case_sha256": digest(encode(request)), "overlay_sha256": manifest_files(content),
              "phases": list(PHASES), "application": BASELINE["stock_request"]()["application"]}
    (dest / "Packet.json").write_bytes(encode(result))
    return result


def check(dest, prior, pin):
    packet = read(dest / "Packet.json")
    request_path = dest / "ConfiguredCase.json"
    request = read(request_path)
    revision = git("rev-parse", "HEAD").decode().strip()
    assert_source(revision)
    raw, custody = prior_packet(prior, pin)
    require(packet["schema"] == "kit.research.solidworks.concentric-annotation-packet.v1"
            and packet["source_revision"] == revision and packet["prior_source_revision"] == BASE
            and packet["application"] == BASELINE["stock_request"]()["application"]
            and packet["phases"] == list(PHASES)
            and request == {"schema": "kit.research.solidworks.concentric-annotation.v1",
                            "case": DISCOVERY, "role": ROLE, "delta_sketch_mm": list(DELTA), **custody}
            and packet["case_sha256"] == digest(request_path.read_bytes())
            and raw == (dest / "Capture/discovery-source.SLDPRT").read_bytes(),
            "annotation request or immutable source differs")
    folder = dest / "Overlay"
    actual = {file.relative_to(folder).as_posix(): digest(file.read_bytes())
              for file in folder.rglob("*") if file.is_file()}
    require(actual == packet["overlay_sha256"] == manifest_files(overlay()), "annotation overlay changed")
    return packet, request


def verify_capture(dest, packet, request):
    path = dest / "Capture"
    owners, records = [], []
    app = packet["application"]
    row = BASELINE["request"](DISCOVERY)
    for phase in PHASES:
        record = read(path / (phase+".json"))
        owner = read(path / (phase+"-owner.json"))
        native = read(path / (phase+"-native.json"))
        require(record["schema"] == "kit.research.solidworks.concentric-annotation-phase.v1"
                and record["phase"] == owner["phase"] == native["phase"] == phase
                and record["pid"] == owner["pid"] == native["pid"]
                and record["configuration_sha256"] == packet["case_sha256"]
                and record["source_sha256"] == request["source_sha256"]
                and record["application_version"] == app["revision"] and record["binary_version"] == app["build"]
                and owner["owned_process_exit_observed"] is True and owner["forced_owned_cleanup"] is False
                and native["initial_documents"] == 0 and native["background_control"] is True
                and native["normal_exit_requested"] is True and native["cleanup_errors"] == [] and "failure" not in native,
                "annotation stage lacks native process or custody evidence")
        owners.append(owner)
        records.append(record)
    edit, reopen = records
    before_owner, after_owner = owners
    prior_owners = tuple(request["prior_owned_processes"].values())
    require(len({owner["pid"] for owner in (*prior_owners,*owners)}) == len(prior_owners)+2
            and max(owner["created"] for owner in prior_owners) < before_owner["created"] < after_owner["created"]
            and reopen["edit_sha256"] == digest((path/(PHASES[0]+".json")).read_bytes()),
            "annotation stage lacks fresh process separation or its edit receipt")
    bracket = BASELINE["stock_request"]()["stock_bracket"]
    equal = BASELINE["vector"]
    for stock in (edit["healthy_control_before"],reopen["healthy_control_after"]):
        require(stock["native_sha256"] == bracket["sha256"]
                and stock["body_count"] == bracket["body_count"] and stock["open_status"] == BASELINE["GOOD"]
                and equal(stock["center_of_mass_mm"],bracket["center_mm"])
                and BASELINE["close_to"](stock["volume_mm3"],bracket["volume_mm3"]),
                "annotation stock bracket differs")
    before = edit["before"]
    origin = before["text_sketch_mm"]
    proposed = [a+b for a,b in zip(origin,DELTA,strict=True)]
    measure = BASELINE["measure"]
    outer_id = measure(edit["before_geometry"],row["inputs"],row["baseline"])[0][ROLE]
    require(edit["open_status"] == BASELINE["GOOD"], "annotation source opened with diagnostics")

    def annotation(value, position):
        require(value["dimension_full_name"].split("@")[:2] == [ROLE,"ConcentricProfile"]
                and value["annotation_name"] == before["annotation_name"]
                and value["arc_id"] == value["attached_arc_id"]
                and BASELINE["close_to"](value["driver_value_mm"],row["inputs"][ROLE])
                and equal(value["text_sketch_mm"],position)
                and equal(value["inner_text_sketch_mm"],before["inner_text_sketch_mm"]),
                "annotation displacement, native attachment or unchanged inner control differs")

    annotation(before,origin)
    require(before["arc_id"]==outer_id, "annotation before-state arc differs from the geometry owner")
    archives = {}
    for kind, position in (("moved",proposed),("restored",origin)):
        reading = edit[kind]
        require(equal(reading["requested_sketch_mm"],position),"annotation API requested the wrong position")
        annotation(reading,position)
        owners_before, _ = measure(edit[kind+"_geometry"],row["inputs"],row["baseline"])
        require(reading["arc_id"] == owners_before[ROLE], "annotation edit binding differs from the active model")
        cold = reopen[kind]
        require(cold["open_status"] == BASELINE["GOOD"],"saved annotation opened with diagnostics")
        for stage, name in (("as_opened","annotation"),("rebuilt","rebuilt_annotation")):
            ids, _ = measure(cold[stage],row["inputs"],row["baseline"])
            annotation(cold[name],position)
            require(cold[name]["arc_id"] == ids[ROLE],"reopened annotation binding differs from the active model")
        file_name = f"annotation-{kind}.SLDPRT"
        raw = (path / file_name).read_bytes()
        saved = {"sha256":digest(raw),"size_bytes":len(raw)}
        require(raw and edit[kind+"_saved"] == {"file":file_name,
                "save_errors":0,"save_warnings":0,**saved}, "annotation save differs from its native receipt")
        archives[file_name] = saved
    return {"schema": "kit.research.solidworks.concentric-annotation-evidence.v1",
            "source_sha256": request["source_sha256"],"prior_packet_sha256":request["prior_packet_sha256"],
            "packet_sha256":digest((dest/"Packet.json").read_bytes()),"archives":archives,
            "phases": [{"pid":owner["pid"],"created":owner["created"]} for owner in owners],
            "receipts": {name:digest((path/name).read_bytes()) for phase in PHASES
                         for name in (phase+".json",phase+"-owner.json",phase+"-native.json")},
            "kit_writer_evaluated":False}


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("action", choices=("render","prepare","check","collect","verify"))
    parser.add_argument("directory",type=Path)
    parser.add_argument("--prior",type=Path)
    parser.add_argument("--prior-pin")
    parser.add_argument("--host",type=Path)
    args = parser.parse_args()
    dest = args.directory.resolve()
    require(not dest.is_relative_to(ROOT),"annotation custody must remain outside source")
    if args.action == "render":
        files = overlay()
        write_overlay(dest,files)
        result = {"phases":list(PHASES),"overlay_sha256":manifest_files(files)}
    else:
        require(args.prior is not None and args.prior_pin is not None,"supply the independently verified discovery packet and its pin")
        prior = args.prior.resolve(strict=True)
        if args.action == "prepare":
            result = prepare(dest,prior,args.prior_pin)
        else:
            packet, request = check(dest,prior,args.prior_pin)
            result = packet
            if args.action == "collect":
                require(args.host is not None,"the designated owner must supply the pinned native host")
                host = read(args.host)
                require(host.pop("verification_mode",None) == "fresh_process" and "routine_queue" not in host,
                        "annotation contrast requires a fresh process for every phase")
                image = Path(host["executable"])
                require(image.is_absolute(),"native SOLIDWORKS image path must be absolute")
                with image.open("rb") as stream:
                    require(file_digest(stream,"sha256").hexdigest() == packet["application"]["image_sha256"],
                            "native SOLIDWORKS image differs from the frozen build")
                run = run_path(str(dest / "Overlay" / CATALOGUE / "RunSolidPhase.py"))["RunSolidPhase"]
                for phase in PHASES:
                    check(dest,prior,args.prior_pin)
                    run(dest/"ConfiguredCase.json",dest/"Capture",host,phase)
            if args.action in {"collect","verify"}:
                result = verify_capture(dest,packet,request)
    print(encode(result).decode(),end="")


if __name__ == "__main__":
    main()
