"""Prepare and verify the whole-sketch versus accepted native region contrast."""

import argparse
from hashlib import file_digest
from math import pi
from pathlib import Path
from runpy import run_path
from subprocess import check_output

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "7df5d5f357d373bf7dd1336870663f1455128aa8"
KIND = "kit.research.solidworks.concentric-region"
PHASES = ("concentric-region-edit", "concentric-region-reopen")
FILES = {"whole_save": "whole-sketch.SLDPRT", "selected_save": "selected-region.SLDPRT",
         "depth_save": "selected-region-depth.SLDPRT"}


def git(*args):
    return check_output(["git", *args], cwd=ROOT)


def pin(name, revision):
    path = (HERE / name).relative_to(ROOT).as_posix()
    return git("cat-file", "blob", f"{revision}:{path}")


helper = HERE / "ConcentricAnnotationCollector.py"
pinned = {"__file__": str(helper), "__name__": "published_concentric_annotation_collector"}
exec(compile(pin(helper.name, BASE), str(helper), "exec"), pinned)
baseline = pinned["BASELINE"]
require, read = pinned["require"], pinned["read"]
encode, digest, replace = pinned["encode"], pinned["digest"], pinned["replace"]
catalogue = pinned["CATALOGUE"]


def source_revision():
    revision = git("rev-parse","HEAD").decode().strip()
    for name in ("ConcentricRegionCollector.py", "ConcentricRegionCapture.cs", "ConcentricRegionRequest.json"):
        require(baseline["normalized"]((HERE/name).read_bytes()) == baseline["normalized"](pin(name,revision)),
                "private region collector differs from checkout revision")
    return revision


def overlay():
    content = pinned["prior_overlay"]()
    member = (catalogue / "Programs/ConcentricCapture.cs").as_posix()
    content[member] = baseline["normalized"](pin("ConcentricCapture.cs",BASE)).encode()
    launcher = (catalogue / "RunSolidWorks.ps1").as_posix()
    original = baseline["normalized"](content[launcher])
    script = replace(original, "'concentric-edit', 'concentric-reopen')]",
                     "'concentric-edit', 'concentric-reopen', 'concentric-region-edit', 'concentric-region-reopen')]")
    anchor = 'if ($Concentric) { [SolidWorksCapture]::CheckConcentricCase($CaseFile) }'
    script = replace(script, anchor, """$Region = $Phase -in @('concentric-region-edit', 'concentric-region-reopen')
if ($Region -and ($Batch -or $QueueDirectory)) { throw 'Region contrast requires a dedicated owned phase.' }
if ($Region) { [SolidWorksCapture]::CheckRegionControl($CaseFile) }
elseif ($Concentric) { [SolidWorksCapture]::CheckConcentricCase($CaseFile) }""")
    content[launcher] = script.encode()
    configured = (catalogue/"ConfiguredCapture.cs").as_posix()
    anchor = '        if(phase=="concentric-author" || phase=="concentric-edit" || phase=="concentric-reopen") {'
    content[configured] = replace(baseline["normalized"](content[configured]),anchor,'''        if(phase=="concentric-region-edit" || phase=="concentric-region-reopen") {
            RunRegionConfigured(application as ISldWorks,repo,output,configuration,phase);
            return;
        }
''' + anchor).encode()
    source = HERE/"ConcentricRegionCapture.cs"
    content[(catalogue/"Programs"/source.name).as_posix()] = baseline["normalized"](source.read_bytes()).encode()
    return content


def inputs(prior, prior_pin):
    frozen = read(HERE/"ConcentricRegionRequest.json")
    intent = baseline["request"](pinned["DISCOVERY"])
    require(frozen["schema"]==KIND+"-request.v1" and frozen["package_revision"]==BASE
            and frozen["case"]==intent["id"] and frozen["depth_only_mm"]==intent["edits"]["depth_mm"]
            and frozen["baseline"]==intent["baseline"]
            and frozen["depth_only"]==intent["edit_expectations"]["depth_mm"],
            "region analytic freeze conflicts with the original discovery case")
    raw, custody = pinned["prior_packet"](prior,prior_pin)
    return raw, {"schema":KIND+".v1","case":intent["id"],"depth_only_mm":frozen["depth_only_mm"],**custody}


def packet(request, content):
    return {"schema":KIND+"-packet.v1","source_revision":source_revision(),"overlay_base":BASE,
            "request_sha256":digest(encode(request)), "sources":pinned["manifest_files"](content),
            "phases":list(PHASES),"application":baseline["stock_request"]()["application"]}


def prepare(dest, raw, request, expected, content):
    require(len(str(dest/"Capture/selected-region-depth.SLDPRT").encode("utf-16-le"))//2<260,
            "region capture path exceeds native limit")
    dest.mkdir()
    pinned["write_overlay"](dest/"Overlay",content)
    (dest/"Capture").mkdir()
    (dest/"Capture/discovery-source.SLDPRT").write_bytes(raw)
    (dest/"ConfiguredCase.json").write_bytes(encode(request))
    (dest/"Packet.json").write_bytes(encode(expected))


def check(dest, raw, request, expected):
    folder = dest/"Overlay"
    mounted = {file.relative_to(folder).as_posix():digest(file.read_bytes())
               for file in folder.rglob("*") if file.is_file()}
    require(mounted==expected["sources"] and (dest/"Packet.json").read_bytes()==encode(expected)
            and (dest/"ConfiguredCase.json").read_bytes()==encode(request)
            and (dest/"Capture/discovery-source.SLDPRT").read_bytes()==raw,
            "region overlay, request or immutable source differs")


def region(member, model, arc_ids):
    require(member["kind"]=="region" and member["owner_matches"] is True,
            "accepted member is not owned by the discovery sketch")
    loops = sorted(member["loops"], key=lambda loop: loop["outer"])
    require([loop["outer"] for loop in loops]==[False,True],"region lacks one inner and one outer loop")
    sense = []
    bindings = []
    for loop, role in zip(loops,("inner_radius_mm","outer_radius_mm"),strict=True):
        edge, = loop["edges"]
        radius = model[role]
        axis = edge["axis"]
        require(baseline["close_to"](edge["radius_mm"],radius)
                and baseline["vector"](edge["center_mm"],[*model["center_xy_mm"],0])
                and baseline["vector"]([abs(v) for v in axis],[0,0,1])
                and baseline["close_to"](edge["circle_parameter_span"],2*pi),
                "accepted region loops are not the two complete authored circles")
        direction = (1 if axis[2]>0 else -1) * (1 if edge["coedge_edge_same_sense"] else -1) * (1 if edge["edge_curve_same_sense"] else -1)
        sense.append(direction)
        bindings.append({"role":role,"arc_id":arc_ids[role],"derived_sense_world_z":direction})
    require(sum(sense)==0,"accepted nested loops have the same directed use")
    return bindings


def measure(reading, model, analytic, selected):
    ids,_ = baseline["measure"](reading,model,analytic)
    accepted = reading["accepted_members"]
    if selected:
        member, = accepted
        return region(member,model,ids)
    return accepted


def verify(dest, request, expected):
    path = dest/"Capture"
    owners, records = [], []
    app = expected["application"]
    row = baseline["request"](pinned["DISCOVERY"])
    for phase in PHASES:
        record = read(path/(phase+".json"))
        owner = read(path/(phase+"-owner.json"))
        native = read(path/(phase+"-native.json"))
        require(record["schema"]==KIND+"-phase.v1" and record["phase"]==owner["phase"]==native["phase"]==phase
                and record["pid"]==owner["pid"]==native["pid"] and record["source_sha256"]==request["source_sha256"]
                and record["configuration_sha256"]==expected["request_sha256"]
                and record["application_version"]==app["revision"] and record["binary_version"]==app["build"]
                and owner["owned_process_exit_observed"] is True and owner["forced_owned_cleanup"] is False
                and native["initial_documents"]==0 and native["background_control"] is True
                and native["normal_exit_requested"] is True and native["cleanup_errors"]==[] and "failure" not in native,
                "region phase lacks application, process or input custody")
        owners.append(owner)
        records.append(record)
    edit, reopen = records
    prior_owners = tuple(request["prior_owned_processes"].values())
    require(len({o["pid"] for o in (*prior_owners,*owners)})==5
            and max(o["created"] for o in prior_owners)<owners[0]["created"]<owners[1]["created"]
            and reopen["edit_sha256"]==digest((path/(PHASES[0]+".json")).read_bytes()),
            "region phases did not preserve distinct fresh ownership or its receipt")
    bracket = baseline["stock_request"]()["stock_bracket"]
    for stock in (edit["healthy_control_before"],reopen["healthy_control_after"]):
        require(stock["native_sha256"]==bracket["sha256"] and stock["open_status"]==baseline["GOOD"]
                and stock["body_count"]==bracket["body_count"]
                and baseline["close_to"](stock["volume_mm3"],bracket["volume_mm3"])
                and baseline["vector"](stock["center_of_mass_mm"],bracket["center_mm"]),"region stock bracket differs")
    inputs = row["inputs"]
    require(edit["open_status"]==baseline["GOOD"],"original discovery archive reported open diagnostics")
    has_region = "selected_save" in edit
    require(has_region==("depth_save" in edit)
            and set(reopen["reopened"])==({"whole_save","selected_save","depth_save"} if has_region else {"whole_save"}),
            "region archive or fresh reopen roster differs")
    whole = measure(edit["whole"],inputs,row["baseline"],False)
    if has_region:
        require(edit["selection"]["annular_candidate_count"]==1
                and edit["selection"]["selection_mark"]==4
                and edit["selection"]["modify_definition_returned"] is True
                and all(o["kind"]!="region" for o in whole),"the accepted region was not an independent contrast")
        original_ids,_ = baseline["measure"](edit["whole"],inputs,row["baseline"])
        region(edit["selection"]["preselection"],inputs,original_ids)
    archives = {}
    observed = {}
    for key in reopen["reopened"]:
        filename = FILES[key]
        archive = path/filename
        saved = edit[key]
        require(not archive.is_symlink() and archive.resolve().parent==path,"region archive escapes native capture custody")
        raw = archive.read_bytes()
        hashes = {"sha256":digest(raw),"size_bytes":len(raw)}
        require(raw and saved=={"file":filename,"save_errors":0,"save_warnings":0,**hashes},"region saved archive digest differs")
        archive_state = reopen["reopened"][key]
        require(archive_state["open_status"]==baseline["GOOD"],"region archive reopened with diagnostics")
        selected = key!="whole_save"
        model = {**inputs,"depth_mm":request["depth_only_mm"]} if key=="depth_save" else inputs
        analytic = row["edit_expectations"]["depth_mm"] if key=="depth_save" else row["baseline"]
        current = edit[{"whole_save":"whole","selected_save":"selected","depth_save":"depth_only"}[key]]
        before = measure(current,model,analytic,selected)
        after = [measure(archive_state[stage],model,analytic,selected) for stage in ("as_opened","rebuilt")]
        if selected:
            require(before==after[0]==after[1],"region loop/member binding changed on fresh reopen")
        elif has_region:
            require(all(member["kind"]!="region" for result in after for member in result),
                    "whole-sketch control was normalized to a region after reopen")
        archives[filename] = hashes
        observed[key] = {"before":before,"after":after}
    if has_region:
        require(observed["selected_save"]["before"]==observed["depth_save"]["before"],
                "the depth-only edit changed the accepted region ownership")
    return {"schema":KIND+"-evidence.v1","status":"independent_region_accepted" if has_region else "selection_unresolved",
            "source_sha256":request["source_sha256"],"prior_packet_sha256":request["prior_packet_sha256"],
            "packet_sha256":digest(encode(expected)),"archives":archives,"native_observations":observed,
            "selection_attempt":edit["selection"],"owners":owners,
            "receipts": {name:digest((path/name).read_bytes()) for phase in PHASES
                         for name in (phase+".json",phase+"-owner.json",phase+"-native.json")},
            "kit_writer_evaluated":False}


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("action",choices=("render","prepare","check","collect","verify"))
    parser.add_argument("directory",type=Path)
    parser.add_argument("--prior",type=Path)
    parser.add_argument("--prior-pin")
    parser.add_argument("--host",type=Path)
    args = parser.parse_args()
    dest = args.directory.resolve()
    require(not dest.is_relative_to(ROOT),"use private region custody outside source")
    content = overlay()
    if args.action=="render":
        pinned["write_overlay"](dest,content)
        result = {"phases":list(PHASES),"sources":pinned["manifest_files"](content)}
    else:
        require(args.prior is not None and args.prior_pin is not None,"supply the completed discovery run and its exact packet digest")
        previous = args.prior.resolve(strict=True)
        raw, request = inputs(previous,args.prior_pin)
        result = expected = packet(request,content)
        if args.action=="prepare":
            prepare(dest,raw,request,expected,content)
        else:
            check(dest,raw,request,expected)
        if args.action=="collect":
            require(args.host is not None,"supply the designated native fresh-process host")
            host = read(args.host)
            require(host.pop("verification_mode",None)=="fresh_process" and "routine_queue" not in host,
                    "region contrast requires fresh-process mode")
            image = Path(host["executable"])
            require(image.is_absolute(),"native SOLIDWORKS image path must be absolute")
            with image.open("rb") as stream:
                require(file_digest(stream,"sha256").hexdigest()==expected["application"]["image_sha256"],
                        "native SOLIDWORKS image differs from the frozen build")
            run = run_path(str(dest/"Overlay"/catalogue/"RunSolidPhase.py"))["RunSolidPhase"]
            for phase in PHASES:
                check(dest,raw,request,expected)
                run(dest/"ConfiguredCase.json",dest/"Capture",host,phase)
        if args.action in {"collect","verify"}:
            result = verify(dest,request,expected)
    print(encode(result).decode(),end="")


if __name__=="__main__":
    main()
