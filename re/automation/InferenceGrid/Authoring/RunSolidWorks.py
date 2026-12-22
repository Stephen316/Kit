# SPDX-License-Identifier: MIT
from pathlib import Path
import argparse, datetime, hashlib, json, subprocess, sys

parser = argparse.ArgumentParser(description="Run the pinned SOLIDWORKS part and assembly corpus offline")
parser.add_argument("--asset", action="append", help="repeat for specific corpus paths")
parser.add_argument("--resume", type=Path, help="previous run directory")
parser.add_argument("--config", type=Path, default=Path("Runner.json"))
parser.add_argument("inputs", nargs="*", type=Path, help="local file or directory, recursively scanned")
args = parser.parse_args()
if args.inputs and args.asset:
    parser.error("choose either local inputs or manifest assets")
profile = args.config.resolve(strict=True)
home = profile.parent
config = json.loads(profile.read_bytes())
if config.get("working_only") and not (args.inputs or args.resume):
    parser.error("this profile requires a working file or directory")
root = Path(__file__).resolve().parents[4]
if root != Path(config["root"]).resolve(strict=True):
    raise SystemExit("Use the configured runner checkout")
if args.resume:
    run = args.resume.resolve(strict=True)
    job = json.loads((run / "Request.json").read_bytes())
    if args.inputs or args.asset or job["config"] != config:
        raise SystemExit("Resume requires the original configuration and no new asset arguments")
else:
    run = home / "Runs" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    run.mkdir(parents=True)
    job = dict(config=config, assets=args.asset or [], inputs=[str(p.resolve()) for p in args.inputs])
    (run / "Request.json").write_text(json.dumps(job, indent=2))
print("SOLIDWORKS output", run, flush=True)
reader = config["reader"]
dest = run / "Output"
if job.get("inputs"):
    from WorkingFiles import Run, Save
    from WorkingResume import Runner,Ownership
    from contextlib import ExitStack
    stack=ExitStack()
    stack.enter_context(Ownership(run))
    if args.resume:
        dest.mkdir(exist_ok=True)
        Save(dest / "Documents.json", dict(documents={}, holds={}, reader=reader, state="running",
                                           portable_complete=False, native_acceptance="not_established"))
        for previous in (run / "Results.txt", run / "Retry.json", run / "GapRanking.json"):
            if previous.exists():
                previous.replace(previous.with_suffix(previous.suffix + ".previous"))
    Runner(root,config["revision"])
    data, publish = Run(job["inputs"], run, reader, config.get("learning"),config.get("component_libraries",[]),
               runner_revision=config["revision"],guard=config.get("guard"),snapshot=config.get("snapshot"),defer_publication=True)
    code = 3 if data["holds"] else 0
else:
    command = [sys.executable, "-B", "re/automation/InferenceGrid/Authoring/DecodeJob.py",
        "--revision", config["revision"], "--reader", reader["root"], "--reader-revision", reader["revision"],
        "--manifest-sha256", reader["manifest_sha256"], "--guard", config["guard"], "--snapshot", config["snapshot"],
        "--output", str(dest)]
    for asset in job["assets"]:
        command.extend(["--asset", asset])
    code = subprocess.call(command, cwd=root)
    if code not in (0,3):
        raise SystemExit(code)
    index = dest / "Documents.json"
    raw = index.read_bytes()
    state = json.loads((dest / "Supervisor.json").read_bytes())
    if state["status"] != "settled" or hashlib.sha256(raw).hexdigest() != state["workers"]["document_index"]["sha256"]:
        raise SystemExit("No settled document index")
    data = json.loads(raw)
rows = [f"{len(data['documents'])} research documents, {len(data['holds'])} holds. Native conversion unqualified.", "", "Documents"]
for label in ("face_calibration","face_calibration_cycle","tangent_projection","tangent_qualification","hole_termination_cycle","hole_termination_challenge","hole_depth_challenge","hole_depth_qualification","offset_qualification","offset_projection"):
    if data.get(label):
        rows.append("  "+label.replace("_"," ")+" "+json.dumps(data[label]))
if data.get("mate_controls"):
    rows.append("  mate endpoint controls "+json.dumps(data["mate_controls"]))
if data.get("assembly_challenge"):
    rows.append("  assembly component state controls " + json.dumps(data["assembly_challenge"]))
if data.get("hole_support_cycle"):
    rows.append("  hole support validation " + json.dumps(data["hole_support_cycle"]))
if data.get("hole_support_challenge"):
    rows.append("  hole support challenge " + json.dumps(data["hole_support_challenge"]))
if data.get("offset_comparison"):
    rows.append("  offset comparison " + json.dumps(data["offset_comparison"]))
if data.get("offset_challenge"):
    rows.append("  offset challenge " + json.dumps(data["offset_challenge"]))
if data.get("tangent_fixture"):
    rows.append("  tangent fixture " + json.dumps(data["tangent_fixture"]))
if data.get("tangent_comparison"):
    rows.append("  tangent comparison " + json.dumps(data["tangent_comparison"]))
if data.get("tangent_challenge"):
    rows.append("  tangent challenge " + json.dumps(data["tangent_challenge"]))
for source, item in data["documents"].items():
    rows.append(f"{source} -> {dest / item['directory'] / 'document.json'}")
    if item.get("relationships"):
        comparison = item["relationships"]
        if comparison["status"] == "held":
            rows.append("  relationship comparison held " + comparison["reason"])
        else:
            rows.append(f"  research relationships {comparison['changed']} proposed changes, document unchanged")
            if comparison.get("support_hold"):
                hold = comparison["support_hold"]
                rows.append(f"  sketch support held for profiles {hold['profile_ids']} {hold['reason']}")
                if "cap_candidate" in hold:
                    cap = hold["cap_candidate"]
                    rows.append(f"    embedded face candidate {cap['profile']} on {cap['producer']}, plane unresolved")
            replay = comparison.get("neutral_replay")
            if replay:
                if replay["status"] == "validated_copy":
                    rows.append("  in-memory sketch and curve copy " + replay["candidate_sha256"]
                                + ", operation unverified, curve suffix unread")
                else:
                    rows.append("  relationship copy held " + replay["reason"])
            if comparison.get("plane_parent_hold"):
                rows.append("  plane parent held " + comparison["plane_parent_hold"]["reason"])
            if comparison["curve_hold"]:
                rows.append("  curve source held " + comparison["curve_hold"]["reason"])
            if comparison.get("stop", {}) and comparison["stop"]["reason"] == "completed extrusion":
                rows.append("  typed comparison stops after the first extrusion")
            for hold in comparison.get("origin_holds", []):
                rows.append("  origin comparison held " + hold["reason"])
            for edge in comparison["edges"]:
                if edge["changed"]:
                    rows.append(f"    {edge['owner']} {edge['field']} {edge['before']} -> {edge['candidate']}")
    if item.get("mate_placements"):
        rows.append("  mate endpoint placements "+json.dumps(item["mate_placements"]))
    if item.get("mate_classes"):
        rows.append("  mate classes "+json.dumps(item["mate_classes"]))
    if item.get("mate_sources"):
        rows.append("  mate sources " + json.dumps(item["mate_sources"]))
    if item.get("assembly_placement"):
        rows.append("  assembly placement " + json.dumps(item["assembly_placement"]))
    if item.get("library"):
        library=item["library"]
        rows.append("  library " + library["status"] + " " + library.get("reason",""))
        for candidate in library.get("components",[]):
            rows.append("    " + candidate["definition"] + " " + candidate["status"] + " " +
                        candidate.get("path",candidate["native_reference"]) + " " + candidate.get("identity_check",{}).get("status",""))
    for edge in item.get("components",[]):
        rows.append("  component " + edge["status"] + " " + edge["path"] + " " + edge.get("identity_check",{}).get("status",""))
    if item.get("scalar_proposal"):
        proposal=item["scalar_proposal"]
        rows.append("  held scalar candidate "+proposal["slot"]+" "+proposal["artifact"]+" "+proposal["reason"])
    for recovery in item.get("recovered_diagnostics",[]):
        rows.append("  resolved "+recovery["code"]+" via "+recovery["resolution"])
    if item.get("property_read"):
        rows.append("  property inspection " + item["property_read"]["status"])
    if "mass_cache" in item:
        rows.append("  saved mass cache " + item["mass_cache"]["status"] + " " + json.dumps(item["mass_cache"]["fields"]))
    for owner,radius in item.get("fillet_radii",{}).items():
        value=(str(radius["fields"]["radius"]["millimetres"])+" mm" if radius["status"]=="provisional_radius"
               else "held "+radius["reason"])
        rows.append("  stored fillet radius "+owner+" "+value)
    for candidate in item.get("radius_candidates",[]):
        rows.append("  fillet " + candidate["status"] + " " + json.dumps(candidate))
    for owner,pose in item.get("hole_placements",{}).items():
        value=("center mm "+str(pose["center_world_mm"])+" axis "+str(pose["axis_world"])
               if pose["status"]=="provisional" else pose["reason"])
        rows.append("  saved hole placement "+owner+" "+pose["status"]+" "+value)
    for owner,diameter in item.get("hole_diameters",{}).items():
        value=str(diameter["fields"]["diameter_mm"])+" mm" if diameter["status"]=="provisional" else diameter["reason"]
        rows.append("  saved hole diameter "+owner+" "+diameter["status"]+" "+value)
    for owner,support in item.get("hole_supports",{}).items():
        rows.append("  saved hole support "+owner+" "+support["status"]+" "+json.dumps(support.get("native_reference",support.get("reason"))))
    for owner,end in item.get("hole_ends",{}).items():
        rows.append("  saved hole end "+owner+" "+end["status"]+" "+end.get("termination",end.get("reason","")))
        if end.get("depth_mm") is not None:
            rows.append("  saved blind depth "+str(end["depth_mm"])+" mm")
        elif end.get("depth_hold"):
            rows.append("  blind depth held "+end["depth_hold"])
    if "hole_model" in item:
        model=item["hole_model"]
        rows.append("  hole research model "+model["status"]+" "+model.get("reason",model.get("artifact","")))
    if "hole_termination" in item:
        end=item["hole_termination"]
        rows.append("  hole termination "+end["status"]+" "+end.get("termination",end.get("reason","")))
    if "sweep_candidate" in item:
        rows.append("  unverified sweep " + json.dumps(item["sweep_candidate"]))
    if "sweep" in item:
        rows.append("  independently checked sweep rule " + json.dumps(item["sweep"]["fields"]))
    if "radius_model" in item:
        model=item["radius_model"]
        if "artifact" in model:
            rows.append(f"  measured radius {model['radius_mm']} mm -> {dest / item['directory'] / model['artifact']}")
        else:
            rows.append("  radius model held " + model["reason"])
    if "radius" in item:
        rows.append("  independently checked radius rule " + json.dumps(item["radius"]["fields"]))
    if "timeline_candidates" in item:
        labels=item["timeline_candidates"]
        rows.append("  inferred feature types " + labels["status"] + " " + str(len(labels.get("candidates",{}))))
    if "hole_profile" in item:
        hole=item["hole_profile"]
        rows.append("  local hole profile " + hole["status"] + " " + hole.get("reason",""))
        if hole.get("fields"):
            h=hole["fields"]
            rows.append(f"    {h['owner']} center {h['center_local_mm']} mm, diameter {h['diameter_mm']} mm, world position {h['world_position_status']}")
            frame=hole.get("exact_frame",{})
            if frame.get("status")=="measured_source":
                rows.append(f"    retained native center {frame['frame']['center_world_mm']} mm, face owner unverified")
    if "revolve_rectangle" in item:
        radial=item["revolve_rectangle"]
        rows.append("  revolve profile " + radial["status"] + " " + radial.get("reason",""))
        if radial.get("fields"):
            profile=radial["fields"]
            for field in radial["detail"]["dimensions"]:
                rows.append(f"    {field['name']} {field['value_m']} m")
            rows.append("    axis link " + radial["axis_link_status"])
            rows.append(f"    {profile['owner']} {profile['area_mm2']} mm? on {profile['support']}")
    if "feature_rectangles" in item:
        rectangles=item["feature_rectangles"]
        rows.append("  feature rectangles " + rectangles["status"] + " " + rectangles.get("reason",""))
        for owner in rectangles.get("owners",[]):
            rows.append(f"    {owner['owner']} {owner['area_mm2']} mm? on {owner['support']} with {len(owner['constraints'])} constraints")
        for hold in rectangles.get("holds",[]):
            rows.append("    held " + json.dumps(hold))
    if "rectangle_geometry" in item:
        rows.append("  rectangle geometry " + json.dumps(item["rectangle_geometry"]))
    if "circle_geometry" in item:
        rows.append("  circle geometry " + json.dumps(item["circle_geometry"]))
    if "circle_candidate" in item:
        rows.append("  circle candidate " + json.dumps(item["circle_candidate"]))
    if "sketch_candidates" in item:
        rows.append("  sketch candidate " + json.dumps(item["sketch_candidates"]))
    if "sketch_lengths" in item:
        lengths=item["sketch_lengths"]
        rows.append("  sketch lengths " + lengths["status"] + " " + lengths.get("reason",""))
        for owner in lengths.get("owners",[]):
            rows.append("    " + owner["owner"] + " " + json.dumps({f["name"]:f["value"] for f in owner["fields"]}) + " m")
    if "measured_timeline" in item:
        timeline=item["measured_timeline"]
        rows.append("  native feature types " + timeline["status"] + " " +
                    str(len(timeline.get("matches",{}))) + " matched " + timeline.get("reason",""))
        for owner,check in timeline.get("typed_checks",{}).items():
            rows.append("  typed operation " + owner + " " + json.dumps(check))
    for candidate in item.get("extrusion_candidates",[]):
        if "training_comparison" in candidate:
            comparison=candidate["training_comparison"]
            rows.append("  extrusion "+candidate["owner"]+" "+comparison["status"]+" "+
                        json.dumps(comparison["native_metres"])+" held "+candidate["reason"])
    if "measured_boss" in item:
        boss=item["measured_boss"]
        if boss["status"]=="native_field_match":
            rows.append("  measured boss depth " + json.dumps(dict(owner=boss["owner"],value_m=boss["native_depth_m"],build=boss["build"],status=boss["status"])))
        else:
            rows.append("  boss comparison " + boss["status"] + " " + boss.get("reason",""))
    if item.get("mirror"):
        rows.append("  mirror " + json.dumps(item["mirror"]))
    if item.get("mirror_comparison"):
        rows.append("  mirror comparison " + item["mirror_comparison"]["status"])
    for offset in item.get("offset_switches",[]):
        rows.append("  start offset reversal " + json.dumps(offset))
    for key in ("tangent_projection","offset_projection"):
        for field in item.get(key,{}).get("rows",[]):
            rows.append("  "+key+" "+json.dumps(field))
    for switch in item.get("tangent_switches",[]):
        rows.append("  fillet tangent propagation " + json.dumps(switch))
    for owner,pair in item.get("thin_extents",{}).items():
        if pair["status"]=="provisional":
            fields=pair["fields"]
            rows.append("  thin boss "+owner+" axial depth "+str(fields["axial_depth"]["millimetres"])+
                        " mm wall interval "+str(fields["wall_interval_mm"])+" mm")
        else:
            rows.append("  thin boss "+owner+" held "+pair["reason"])
    for owner,pair in item.get("directed_depths",{}).items():
        value=(" and ".join(str(pair["fields"][side]["millimetres"])+" mm" for side in ("first","second"))
               if pair["status"]=="provisional" else pair["reason"])
        rows.append("  boss depths "+owner+" "+pair["status"]+" "+value)
    for direction in item.get("directions",[]):
        rows.append("  boss direction " + json.dumps(direction))
    for merge in item.get("merge_results",[]):
        rows.append("  boss merge " + json.dumps(merge))
    for owner,extent in item.get("midplane_extents",{}).items():
        value=(str(extent["fields"]["axial_interval_mm"])+" mm" if extent["status"]=="provisional"
               else "held "+extent["reason"])
        rows.append("  symmetric boss interval "+owner+" "+value)
    for owner,extent in item.get("plane_extents",{}).items():
        value=(str(extent["fields"]["extent_mm"])+" mm" if extent["status"]=="provisional_extent"
               else "held "+extent["reason"])
        rows.append("  derived up-to-plane extent "+owner+" "+value)
    for plane in item.get("end_planes",[]):
        rows.append("  extrusion end plane " + json.dumps(plane))
    if "cut_validation" in item:
        rows.append("  cut validation " + json.dumps(item["cut_validation"]))
    if "scalar_projection" in item:
        projection = item["scalar_projection"]
        rows.append("  typed research " + projection["status"] + " " + projection.get("reason", ""))
        for candidate in projection.get("candidates", []):
            rows.append(f"    {candidate['owner']} {candidate['field']} = {candidate['value']} {candidate['unit']}")
    if "cut_projection" in item:
        rows.append("  cut " + json.dumps(item["cut_projection"]))
    if "projection" in item:
        rows.append("  " + item["projection"]["learning"] + " " + json.dumps(item["projection"]["fields"]))
rows.extend(["", "Holds"])
rows.extend(f"{k} -> {v}" for k,v in data["holds"].items())
if job.get("inputs"):
    publish("\n".join(rows))
    # Publication can add a hold, so success is decided only after it finishes.
    code = 3 if data["holds"] else 0
    stack.close()
else:
    (run / "Results.txt").write_text("\n".join(rows), encoding="utf-8")
print(f"{len(data['documents'])} research documents, {len(data['holds'])} holds. Native conversion unqualified.",
      run / "Results.txt", sep="\n")
sys.exit(code)
