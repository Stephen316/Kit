"""Prepare, run and verify the private matched P05 signed sweep contrast."""

import argparse
from hashlib import file_digest
from math import radians
from pathlib import Path
from runpy import run_path
from subprocess import check_output
import sys

HERE = Path(__file__).resolve().parent
BASE = "01d7a652a849adee76c962c5221d6cf00307e910"
ROOT = HERE.parents[3]
PHASES = ("first", "second")
KIND = "kit.research.solidworks.signed-annular-sweep"

def git(*args):
    return check_output(["git", *args], cwd=ROOT)


# The signed sweep requires only the published base catalogue utilities.
helper = HERE / "ConcentricCollector.py"
helper_pin = git("cat-file", "blob", f"{BASE}:{helper.relative_to(ROOT).as_posix()}")
prior = {"__file__": str(helper), "__name__": "published_concentric_collector"}
exec(compile(helper_pin, str(helper), "exec"), prior)
CATALOGUE = prior["CATALOGUE"]
CAPTURE = prior["CAPTURE"]
encode, read, require = (prior[name] for name in ("encode","read","require"))
digest, normalized, replace = (prior[name] for name in ("digest","normalized","replace"))
sys.path.insert(0,str(ROOT / "re/automation"))


def source_bytes(name):
    target = HERE/name
    path = target.relative_to(ROOT).as_posix()
    return git("cat-file","blob",f"{BASE}:{path}")


def frozen():
    cfg = read(HERE / "SignedSweepRequest.json")
    require(cfg["schema"]==KIND+".v1" and cfg["source_revision"]==BASE and cfg["observed"] is False,
            "signed-sweep request differs")
    controls = prior["read"](HERE/"GeometryControlObligations.json")
    require(normalized(source_bytes("GeometryControlObligations.json"))
            == normalized((HERE/"GeometryControlObligations.json").read_bytes()),
            "published signed-sweep geometry obligations changed")
    rows = {r["id"]:r for r in controls["additional_observation_requests"]}
    cases = {}
    for case, sense in zip(cfg["cases"],(1,-1),strict=True):
        row = rows[case]
        inputs = row["inputs"]
        require(inputs["direction"]==sense,"frozen signed sweep direction differs")
        cases[case] = ({"recipe":"P05","parameters":{k:v for k,v in inputs.items() if k!="direction"},
                        "options":{"basis":"XZ","direction":sense,"termination":"blind"}},row["expected"])
    first, second = cases.values()
    require(first[0]["parameters"]==second[0]["parameters"] and
            first[1]["volume_mm3"]==second[1]["volume_mm3"] and
            first[1]["surface_area_mm2"]==second[1]["surface_area_mm2"] and
            first[1]["center_mm"]==[second[1]["center_mm"][0],-second[1]["center_mm"][1],second[1]["center_mm"][2]],
            "matched cases must differ only in sweep sense")
    return cfg,cases


def render():
    paths = [CAPTURE, prior["STOCK"],Path("re/automation/PairSpecs.json"),Path("re/automation/FeatureRecipeSpecs.json")]
    names = git("ls-tree","-r","--name-only",BASE,"--",CATALOGUE.as_posix()).decode().splitlines()
    paths.extend(Path(name) for name in names if Path(name).suffix in {".cs",".ps1",".py"})
    content = {p.as_posix():git("cat-file","blob",f"{BASE}:{p.as_posix()}") for p in paths}

    def patch(path, before, after):
        name = path.as_posix()
        content[name] = replace(normalized(content[name]),before,after).encode()

    patch(CAPTURE,"FeatureRevolve2(true,true,false,false,false,false,0,0,angle",
          "FeatureRevolve2(true,true,false,false,reverse,false,0,0,angle")
    patch(CAPTURE,'        row["sketches"]=sketches;','''        row["sketches"]=sketches;
        if(configuredCase!=null && (string)configuredCase["recipe"]=="P05") MeasureSignedSweep(doc,row);''')
    patch(CATALOGUE/"ConfiguredCapture.cs",'Check(recipe=="P03" || (int)options["direction"]==1, "Reverse direction requires P03");',
          'Check(recipe=="P03" || recipe=="P05" || (int)options["direction"]==1, "Reverse direction requires P03 or P05");')
    patch(CATALOGUE/"ValidateSolid.py",'if RecipeKey != "P03" and Options["direction"] != 1:',
          'if RecipeKey not in ("P03", "P05") and Options["direction"] != 1:')
    patch(CATALOGUE/"CheckSolidShape.py",'Factor * (1 - cos(Angle)), Height / 2',
          'Options["direction"] * Factor * (1 - cos(Angle)), Height / 2')
    file = HERE/"SignedSweepCapture.cs"
    content[(CATALOGUE/"Programs"/file.name).as_posix()] = normalized(file.read_bytes()).encode()
    return content


def packet():
    cfg,cases = frozen()
    files = render()
    revision = git("rev-parse","HEAD").decode().strip()
    for name in ("SignedSweepCapture.cs","SignedSweepCollector.py","SignedSweepRequest.json"):
        path = (HERE/name).relative_to(ROOT).as_posix()
        require(normalized(git("cat-file","blob",f"{revision}:{path}"))==normalized((HERE/name).read_bytes()),
                "signed sweep source differs from its checkout revision")
    app = prior["stock_request"]()["application"]
    return {"schema":KIND+"-packet.v1","source_revision":revision,"overlay_base":BASE,
            "request_sha256":digest(encode(cfg)),"application":app,"phases":list(PHASES),
            "cases":{i:digest(encode(case)) for i,(case,_) in cases.items()},
            "sources":{name:digest(raw) for name,raw in files.items()}},files,cases


def verify_files(dest, expected, cases):
    require((dest/"Packet.json").read_bytes()==encode(expected),"signed sweep packet differs from the frozen source")
    folder = dest/"Overlay"
    sources = {f.relative_to(folder).as_posix():digest(f.read_bytes()) for f in folder.rglob("*") if f.is_file()}
    require(sources==expected["sources"],"signed sweep overlay differs from its packet")
    for identifier,(case,_) in cases.items():
        require((dest/identifier/"ConfiguredCase.json").read_bytes()==encode(case),"signed sweep case was altered")


def observed(reading, case, expectation=None):
    equal = prior["close_to"]
    sign = case["options"]["direction"]
    params = case["parameters"]
    row = reading["signed_sweep"]
    sketch, = reading["sketches"]
    revolution, = (f for f in reading["feature_tree"] if f["name"]=="Revolution")
    direction = revolution["operation"]["reverse_direction"]
    angle = revolution["operation"]["angle_rad"]
    driver, = (d for d in revolution["dimensions"] if d["name"]=="angle_deg")
    axis, = (e for e in sketch["entities"] if e["construction"])
    require("AnnulusProfile" in row["parents"] and row["is_boss"] is True and row["thin"] is False
            and row["operation_type"] in (0,3) and row["axis_type"] in (10,24)
            and row["axis_id"]==row["profile_axis_id"]==axis["id"]
            and prior["vector"](axis["start_world_mm"],[0,0,0])
            and prior["vector"](axis["end_world_mm"],[0,0,20])
            and any(rel["type"]==17 and any(e.get("id")==axis["id"] and "segment_type" in e for e in rel["entities"])
                    for rel in sketch["relations"])
            and direction is (sign<0) and equal(angle,radians(params["angle_deg"]))
            and driver["driven_state"]==2 and driver["full_name"].split("@")[:2]==["angle_deg","Revolution"],
            "native revolution sense, driving angle or actual fixed axis ownership differs")
    r, outer, h = (params[name] for name in ("inner_radius_mm","outer_radius_mm","height_mm"))
    points = [(round(x,6),0,round(z,6)) for x,z in ((r,0),(outer,0),(outer,h),(r,h))]
    meridian = {frozenset((points[i-1],points[i])) for i in range(4)}
    edges = [e for e in sketch["entities"] if not e["construction"]]
    require(len(edges)==4 and {frozenset(tuple(round(v,6) for v in e[k])
            for k in ("start_world_mm","end_world_mm")) for e in edges}==meridian,
            "native meridian does not preserve the rectangular section")
    if expectation is not None:
        require(row["topology"]==[6,12,8]
                and equal(reading["volume_mm3"],expectation["volume_mm3"])
                and equal(row["surface_area_mm2"],expectation["surface_area_mm2"])
                and prior["vector"](reading["center_of_mass_mm"],expectation["center_mm"]),
                "matched signed sweep topology or measured geometry differs")
    return {"angle_rad_signed":sign*angle,"topology":row["topology"],
            "surface_area_mm2":row["surface_area_mm2"],"volume_mm3":reading["volume_mm3"],
            "centroid_mm":reading["center_of_mass_mm"],
            "volume_first_moments_mm4":[reading["volume_mm3"]*v for v in reading["center_of_mass_mm"]],
            "axis_id":row["axis_id"],"profile_parent":"AnnulusProfile"}


def measured(dest, cases, metadata):
    from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid

    app = metadata["application"]
    bracket = prior["stock_request"]()["stock_bracket"]
    result = {}
    for identifier,(case,expectation) in cases.items():
        directory = dest/identifier
        evidence = VerifySolid(case,directory)
        receipt = evidence["measurements"]
        require(receipt["exact_application_build"]==app["revision"] and receipt["executable_file_version"]==app["build"]
                and all(o["forced_owned_cleanup"] is False for o in evidence["native_owners"]),
                "signed sweep build or native owned shutdown differs")
        obs = receipt["observations"]
        for role in ("healthy_control_before","healthy_control_after"):
            stock = obs[role]
            require(stock["native_sha256"]==bracket["sha256"] and stock["open_status"]==prior["GOOD"]
                    and stock["body_count"]==bracket["body_count"]
                    and prior["close_to"](stock["volume_mm3"],bracket["volume_mm3"])
                    and prior["vector"](stock["center_of_mass_mm"],bracket["center_mm"]),"signed sweep stock control differs")
        require(obs["fresh_reopen"]["open_status"]==prior["GOOD"],"signed sweep reopen reported diagnostics")
        baseline = observed(obs["baseline"],case,expectation)
        for reading in (obs["fresh_reopen"]["measurements"],obs["unchanged_rebuild"]):
            observed(reading,case,expectation)
        for item in obs["edits"]:
            name = item["parameter"]
            current = case["parameters"][name]
            value = (current/2 if name=="angle_deg" else
                     (current+case["parameters"]["outer_radius_mm"])/2 if name=="inner_radius_mm" else current*1.1)
            changed = {**case,"parameters":{**case["parameters"],name:value}}
            observed(item["edited"],changed)
            observed(item["restored"],case,expectation)
            observed(obs["reopened_files"][item["saved_file"]],changed)
        for name,value in obs["reopened_files"].items():
            if "-edit-" not in name:
                observed(value,case,expectation)
        keys = {"file","sha256","size_bytes"}
        result[identifier] = {"baseline":baseline,"phases":evidence["native_owners"],
            "archives":[{key:row[key] for key in sorted(keys)} for row in evidence["archives"]],
            "measurements_sha256":digest((directory/"P05/measurements.json").read_bytes()),
            "receipt_sha256":digest((directory/"P05/receipt.json").read_bytes())}
    require(len({o["pid"] for row in result.values() for o in row["phases"]})==4,
            "matched author/reopen runs must use four distinct owned identities")
    return {"schema":KIND+"-evidence.v1","samples":result,"packet_sha256":digest(encode(metadata)),
            "kit_writer_evaluated":False}


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("action",choices=("prepare","check","collect","verify"))
    parser.add_argument("directory",type=Path)
    parser.add_argument("--host",type=Path)
    args = parser.parse_args()
    dest = args.directory.resolve()
    require(not dest.is_relative_to(ROOT),"signed sweep custody must remain outside source")
    meta,files,cases = packet()
    if args.action=="prepare":
        require(all(len(str(dest/name/"P05/P05-solidworks-edit-inner_radius_mm-0000000000.SLDPRT").encode("utf-16-le"))//2<260
                    for name in cases),"signed sweep native output path exceeds application limits")
        dest.mkdir()
        for name, raw in files.items():
            path = dest / "Overlay" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        for identifier,(case,_) in cases.items():
            (dest/identifier).mkdir()
            (dest/identifier/"ConfiguredCase.json").write_bytes(encode(case))
        (dest/"Packet.json").write_bytes(encode(meta))
    else:
        verify_files(dest,meta,cases)
    if args.action in {"collect","verify"}:
        sys.path.insert(0,str(dest/"Overlay/re/automation"))
    if args.action=="collect":
        require(args.host is not None,"supply the pinned owner native host configuration")
        host = read(args.host)
        require(host.pop("verification_mode",None)=="fresh_process" and "routine_queue" not in host,
                "matched sweep requires fresh-process mode")
        image = Path(host["executable"])
        require(image.is_absolute(),"SOLIDWORKS image path must be absolute")
        with image.open("rb") as stream:
            require(file_digest(stream,"sha256").hexdigest()==meta["application"]["image_sha256"],
                    "matched sweep installation differs")
        run = run_path(str(dest/"Overlay"/CATALOGUE/"RunSolidPhase.py"))["RunSolidPhase"]
        for identifier in cases:
            for phase in PHASES:
                verify_files(dest,meta,cases)
                directory = dest/identifier
                run(directory/"ConfiguredCase.json",directory,host,phase)
    result = measured(dest,cases,meta) if args.action in {"collect","verify"} else meta
    print(encode(result).decode(),end="")


if __name__=="__main__":
    main()
