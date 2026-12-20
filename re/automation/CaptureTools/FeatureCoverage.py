# SPDX-License-Identifier: MIT

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
if __package__ is None:
    sys.path.insert(0, str(HERE.parent))

from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
from CaptureTools.Preflight import add_reference_options, plain, references, vendor_enums, write_json

TYPE_PAGE = "SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeature~GetTypeName2.html"
API_HELP = "https://help.solidworks.com/2024/english/api/sldworksapi/"
DESIGN_HELP = "https://help.solidworks.com/2025/english/SolidWorks/sldworks/"
ENUM_NAMES = ("swFeatureNameID_e", "swSelectType_e")
DATA_NAME = r"I[A-Za-z0-9]+FeatureData\d*"

OPERATION_TYPES = {
    "boss_sweep": "Sweep", "boundary_pair": "NetBlend", "center_of_mass_reference": "CenterOfMass",
    "chamfer": "Chamfer", "circular_loft": "Blend", "combine": "CombineBodies", "convert_face_edges": "ProfileFeature",
    "cut_sweep": "SweepCut", "draft_neutral": "Draft", "extend_surface": "ExtendRefSurface",
    "extrude": "Extrusion", "extrude_surface": "ExtruRefSurface", "face_delete": "DelFace",
    "face_edit": "MoveFace", "face_sketch": "ProfileFeature", "fillet": "Fillet", "fixed_chamfer": "Chamfer",
    "fixed_fillet": "Fillet", "mirror_body": "MirrorSolid", "move_body": "MoveCopyBody",
    "offset_surface": "OffsetRefSurface", "planar_surface": "PlanarSurface", "reference": "RefPlane",
    "revolve": "Revolution", "revolve_surface": "RevolvRefSurf", "scale_body": "Scale",
    "sheet_base": "SMBaseFlange", "sheet_break_corner": "BreakCorner", "sheet_convert": "SolidToSheetMetal",
    "sheet_cross_break": "CrossBreak", "sheet_edge_flange": "EdgeFlange", "sheet_flat_config": "FlatPattern",
    "sheet_flat_pattern": "FlatPattern", "sheet_jog": "Jog", "sheet_parameters": "SheetMetal",
    "sheet_sketched_bend": "SM3dBend", "sheet_tab": "SMBaseFlange", "shell": "Shell", "simple_hole": "SketchHole",
    "sketch": "ProfileFeature", "sketch_relation": "ProfileFeature", "surface_sweep": "SweepRefSurface",
    "thicken_surface": "Thicken", "thin_sweep": "Sweep",
}
RECIPE_TYPES = {
    "boundary-cut": "NetBlendCut", "boundary-surface": "NetBlend", "surface-filled": "FillRefSurface",
    "copy-body": "MoveCopyBody", "delete-body": "DeleteBody", "split-body": "Split",
    "curve-composite": "CompositeCurve", "curve-helix": "Helix", "curve-spiral": "Helix",
    "curve-ref-points": "3DSplineCurve", "curve-xyz": "CurveInFile",
    "extrude-thin": "BossThin", "loft-boss": "Blend", "loft-cut": "BlendCut", "loft-surface": "BlendRefSurface",
    "pattern-circular": "CirPattern", "pattern-curve": "CurvePattern", "pattern-linear": "LPattern",
    "pattern-mirror": "MirrorPattern", "pattern-sketch": "SketchPattern", "pattern-table": "TablePattern",
    "ref-axis": "RefAxis", "ref-bounding-box": "BoundingBox", "ref-csys": "CoordSys",
    "ref-mate-reference": "MateReference", "ref-point": "RefPoint",
    "revolve-cut": "RevCut", "revolve-thin": "RevolutionThin",
    "sketch-3d": "3DProfileFeature", "sk-block-definition": "SketchBlockDef", "sk-block-instance": "SketchBlockInst",
    "sm-fold": "Fold", "sm-unfold": "UnFold",
}
TYPE_ALIASES = {"OffsetRefSuface": "OffsetRefSurface"}
FEATURE_ENUM_ALIASES = {
    "BaseFlange": "SMBaseFlange", "BomTableFeature": "BomFeat", "CoordinateSystem": "CoordSys",
    "FeatureFolder": "FtrFolder", "FillPattern": "APattern", "MirrorComponent": "MirrorCompFeat",
}
NON_CREATION_MEMBERS = {
    "CreateCustomBendAllowance", "CreateDefinition", "CreateStructuralMemberGroup",
}
SELECT_ALIASES = {
    "ATTRIBUTES": "Attribute", "BELTCHAINFEATS": "BeltAndChain", "BLOCKDEF": "SketchBlockDef",
    "BLOCKINST": "SketchBlockInst", "BOMFEATURES": "BomFeat", "BOMTEMPS": "BomTemplate",
    "CAMERAS": "CameraFeature", "COMMENTSFOLDER": "CommentsFolder", "COMPONENTS": "Reference",
    "COMPPATTERN": "ReferencePattern", "COORDSYS": "CoordSys", "COSMETICWELDS": "CosmeticWeldBead",
    "CTHREADS": "CosmeticThread", "DATUMAXES": "RefAxis", "DATUMPLANES": "RefPlane",
    "DATUMPOINTS": "RefPoint", "DETAILCIRCLES": "DetailCircle", "EXPLLINES": "ExplodeLineProfileFeature",
    "EXPLSTEPS": "CompExplodeStep", "EXPLVIEWS": "AsmExploder", "FTRFOLDER": "FtrFolder",
    "HELIX": "Helix", "HOLESERIES": "HoleSeries", "INCONTEXTFEAT": "InContextFeatHolder",
    "SKETCHBITMAP": "SketchBitmap", "WELDBEADS": "WeldBeadFeat", "WELDMENT": "WeldmentFeature",
    "WELDMENTTABLEFEATS": "WeldmentTableFeat",
}
OUTSIDE_PART = {
    "DerivedCirPattern": "HIDD_DVE_COMPPAT_DERIVED.htm",
    "DerivedHolePattern": "c_component_patterns.htm",
    "DerivedLPattern": "HIDD_DVE_COMPPAT_DERIVED.htm",
    "GroundPlane": "r_ground_plane_propertymanager.htm",
    "MateController": "t_assembly_mate_controller_add_position.htm",
    "BeltAndChain": "t_Creating_a_Belt_Chain_Assembly_Feature.htm",
    "LocalChainPattern": "r_Assembly_Toolbar.htm",
    "LocalCirPattern": "c_component_patterns.htm",
    "LocalCurvePattern": "HIDD_DVE_COMPPAT_CURVE.htm",
    "LocalLPattern": "c_component_patterns.htm",
    "LocalSketchPattern": "HIDD_DVE_COMPPAT_SKETCH.htm",
    "MirrorCompFeat": "HIDD_DVE_HIDD_DVE_MIRROR_SUBASSEMBLY_FIRST_PAGE.htm",
}
PART_DOCUMENT = {
    "BomFeat": DESIGN_HELP + "t_creating_boms_parts_assemblies.htm",
    "HoleSeries": DESIGN_HELP + "c_Hole_Series_Overview.htm",
    "LiveSection": "https://help.solidworks.com/2024/English/SolidWorks/sldworks/t_instant3d_live_section_planes.htm",
}
DRAWING_ENUM = {
    "AbsoluteView", "AuxiliaryView", "CenterMark", "DetailView", "DrSheet", "HoleTableFeature", "RelativeView",
    "RevisionTableFeature", "SectionAssemView", "SectionPartView", "UnfoldedView",
}


def type_inventory(html):
    start = html.index("String returned by this method")
    table = re.split(r"</table>", html[start:], maxsplit=1, flags=re.I)[0]
    group = None
    rows = {}
    for entry in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.I | re.S):
        cells = [plain(cell).strip() for cell in re.findall(r"<td\b[^>]*>(.*?)</td>", entry, re.I | re.S)]
        if len(cells) != 3:
            continue
        category, name, interface = cells
        group = category or group
        if name:
            key = TYPE_ALIASES.get(name, name)
            rows[key] = dict(group=group, documented_name=name, interfaces=sorted(set(
                re.findall(r"\bI[A-Z][A-Za-z0-9]*\b", interface)
            ) - {"IFeatureManager", "IFeature"}), obsolete=interface == "Obsolete", evidence=["IFeature.GetTypeName2"])
    if not rows or "Dome" not in rows:
        raise ValueError("could not locate the GetTypeName2 feature table")
    return rows


def enum_inventory(docs, names, constants):
    snapshot = vendor_enums(constants, HERE / "PreflightEnums.json")
    pages = {name: sorted(docs / page for page in names if re.search(r"~[^~]*" + name + r"\.html?$", page))
             for name in ENUM_NAMES}
    enums, evidence = {}, {}
    for name in ENUM_NAMES:
        members = snapshot[name]["members"]
        observed = {token for page in pages[name]
                    for token in re.findall(r"\b[sS]w(?:Fm|Sel)\w+\b", page.read_text(encoding="utf-8-sig"))
                    if token in members}
        evidence[name] = dict(pages=[page.name for page in pages[name]], help_members=sorted(observed),
                              interop=constants.name, members_sha256=sha256(json.dumps(members, sort_keys=True).encode()).hexdigest())
        enums[name] = members
    return enums, evidence


def family(name, group):
    if name in {"CornerRelief", "SweptFlange", "TabAndSlot", "Rip"}:
        return "sheet metal"
    if name == "StrctSysMbrFeat":
        return "weldment and structure system"
    if name in {"Helix", "ReferenceCurve"}:
        return "sketch and curve"
    if group == "Body":
        if "pattern" in name.lower():
            return "pattern"
        if re.search(r"Blend|Boss|CutThin|Extrusion|Revolution|RevCut|^Cut$|Rib|Sweep|Emboss|BaseBody", name):
            return "sketch-based feature"
        return "applied feature"
    return {
        "Sketch": "sketch and curve", "Surface": "surface", "Mold": "mold",
        "Sheet Metal": "sheet metal", "Reference Geometry": "reference geometry",
        "Weldment and Structure System": "weldment and structure system",
    }.get(group, (group or "unclassified").lower())


def exclusion(name, row):
    group = row["group"]
    if name in PART_DOCUMENT:
        return None
    if name in OUTSIDE_PART:
        return "Assembly document or component feature", DESIGN_HELP + OUTSIDE_PART[name]
    if group == "Assembly":
        return "Assembly feature in the API type table", API_HELP + TYPE_PAGE
    if group == "Drawing":
        return "Drawing feature in the API type table", API_HELP + TYPE_PAGE
    if name in DRAWING_ENUM:
        return "Drawing view, sheet, markup, or table enum", API_HELP + "SOLIDWORKS.Interop.swconst~SOLIDWORKS.Interop.swconst.swFeatureNameID_e.html"
    if group == "Motion and Simulation" or name.startswith(("AEM", "SimPlot")):
        return "Assembly motion-study feature", DESIGN_HELP + "t_starting_new_motion_study.htm"
    return None


def api_inventory(docs, names, recipe_members):
    pages = sorted(name for name in names if re.search(r"\.IFeatureManager~(?:Insert|Feature|Create)\w*\.html$", name)
                   or (name.count("~") == 2 and name.endswith(".html") and
                       name.split("~")[1].rsplit(".", 1)[-1] + "." + name.rsplit("~", 1)[1][:-5] in recipe_members))
    interfaces = defaultdict(set)
    for name in names:
        match = re.search(r"\.(" + DATA_NAME + r")(?:~|\.html$)", name)
        if match:
            interfaces[match[1]].add(name)
    primary = {name: next((p for p in paths if p.endswith("." + name + ".html")), None)
               for name, paths in interfaces.items()}
    primary = {name: page for name, page in primary.items() if page}
    member_tokens = {page.split("~")[1].rsplit(".", 1)[-1] + "." + page.rsplit("~", 1)[1][:-5] for page in pages}

    def links(page):
        content = (docs / page).read_text(encoding="utf-8-sig", errors="replace")
        hrefs = re.findall(r'href=["\']([^"\']+)["\']', content, re.I)
        return content, hrefs

    members = {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        for page, (content, hrefs) in zip(pages, pool.map(links, pages), strict=True):
            name = page.split("~")[1].rsplit(".", 1)[-1] + "." + page.rsplit("~", 1)[1][:-5]
            definitions = sorted(set(re.findall(r"\b" + DATA_NAME + r"\b", " ".join(hrefs) + " " + plain(content))))
            members[name] = dict(page=page, interfaces=definitions)
        for definition, (_, hrefs) in zip(primary, pool.map(links, primary.values()), strict=True):
            for href in hrefs:
                match = re.search(r"\.IFeatureManager~(\w+)\.html", href)
                key = "IFeatureManager." + match[1] if match else None
                if key in member_tokens and definition not in members[key]["interfaces"]:
                    members[key]["interfaces"].append(definition)
    for member in members.values():
        member["interfaces"].sort()
    return members, sorted(interfaces)


def census(docs, constants):
    html = (docs / TYPE_PAGE).read_bytes()
    rows = type_inventory(html.decode("utf-8-sig"))
    names = [path.name for path in docs.iterdir()]
    enums, enum_sources = enum_inventory(docs, names, constants)
    select = {key: SELECT_ALIASES.get(key[5:].upper()) for key in enums["swSelectType_e"]}
    for symbol in enums["swFeatureNameID_e"]:
        name = FEATURE_ENUM_ALIASES.get(symbol[4:], symbol[4:])
        row = rows.setdefault(name, dict(group=None, documented_name=None, interfaces=[], obsolete=False, evidence=[]))
        row["evidence"].append("swFeatureNameID_e." + symbol)
    insert_recipes = defaultdict(list)
    baseline = defaultdict(list)
    added = defaultdict(list)
    for recipe, builder in sorted(KRecipeBuilders.items()):
        if "solidworks" not in builder["applications"]:
            continue
        operation = builder["operation"]
        if operation == "feature_insert":
            spec = builder["insert"]
            name = spec["type"]
            insert_recipes[spec["owner"] + "." + spec["member"]].append((name, recipe, spec["definition"]))
            target = added
        else:
            name = RECIPE_TYPES.get(recipe) or OPERATION_TYPES[operation]
            target = baseline
        target[name].append(recipe)
        if name not in rows:
            rows[name] = dict(group=None, documented_name=None, interfaces=[], obsolete=False, evidence=[])
        if not rows[name]["evidence"]:
            rows[name]["evidence"].append("Registry capture contract")
    for symbol, target in select.items():
        if target in rows:
            rows[target]["evidence"].append("swSelectType_e." + symbol)
    by_interface = defaultdict(set)
    for name, row in rows.items():
        for interface in row["interfaces"]:
            by_interface[interface].add(name)
    members, interfaces = api_inventory(docs, names, insert_recipes)
    for name, member in members.items():
        declared = insert_recipes[name]
        member["interfaces"] = sorted(set(member["interfaces"]) | {definition for _, _, definition in declared})
        member["type_candidates"] = sorted({target for target, _, _ in declared} | {
            target for interface in member["interfaces"] for target in by_interface[interface]
        })
        member["recipes"] = sorted(recipe for _, recipe, _ in declared)
        if name.split(".")[-1] in NON_CREATION_MEMBERS:
            member["type_candidates"] = []
            member["link_status"] = "definition or options factory"
            continue
        member["link_status"] = ("configured" if declared else "documented interface candidates"
                                 if member["type_candidates"] else "no type link in help")
    for name, row in rows.items():
        recipes = sorted(baseline[name] + added[name])
        if name in PART_DOCUMENT:
            row["evidence"].append(PART_DOCUMENT[name])
        reason, source = (None, None) if recipes else exclusion(name, row) or (None, None)
        row["configured_members"] = sorted(key for key, entries in insert_recipes.items()
                                           if any(target == name for target, _, _ in entries))
        row.update(family=family(name, row["group"]), recipes=recipes,
                   status="covered" if recipes else "not-applicable" if reason else "uncovered",
                   reason=reason)
        if source:
            row["exclusion_source"] = source
    counts = dict(Counter(row["status"] for row in rows.values()))
    before = Counter("covered" if baseline[name] else "not-applicable" if exclusion(name, row) else "uncovered"
                     for name, row in rows.items())
    linked_interfaces = set(by_interface) | {interface for member in members.values() for interface in member["interfaces"]}
    return dict(schema_version=1, type_table=dict(page=TYPE_PAGE, sha256=sha256(html).hexdigest()),
                enum_sources=enum_sources, before=dict(before, recipes=sum(map(len, baseline.values()))),
                after=dict(counts, recipes=sum(map(len, baseline.values())) + sum(map(len, added.values()))),
                features=dict(sorted(rows.items())), creation_members=members,
                definition_interfaces=interfaces, unlinked_interfaces=sorted(set(interfaces) - linked_interfaces),
                selection_types={symbol: dict(value=value, feature=select[symbol])
                                 for symbol, value in enums["swSelectType_e"].items()})


def markdown(report):
    lines = ["# SOLIDWORKS part registry feature coverage", "",
             "Covered means a recipe targets the type in the registry. Native qualification requires separate capture evidence.",
             "FeatureManager overloads and selection tokens are listed separately from feature types.",
             "Before counts the existing builders. After includes the configured insert recipes.", "",
             "| Registry | Recipes | Covered | Uncovered | Not applicable |", "| --- | ---: | ---: | ---: | ---: |"]
    for phase in ("before", "after"):
        row = report[phase]
        lines.append("| " + phase.capitalize() + " | " + " | ".join(
            str(row.get(key, 0)) for key in ("recipes", "covered", "uncovered", "not-applicable")) + " |")
    for status in ("covered", "uncovered", "not-applicable"):
        lines += ["", "## " + status.capitalize(), ""]
        families = defaultdict(list)
        for name, row in report["features"].items():
            if row["status"] == status:
                details = ", ".join(f"`{recipe}`" for recipe in row["recipes"]) or row["reason"]
                if row.get("exclusion_source"):
                    details += f" ([SOLIDWORKS Help]({row['exclusion_source']}))"
                if name in PART_DOCUMENT and not details:
                    details = f"[Part document evidence]({PART_DOCUMENT[name]})"
                families[row["family"]].append(f"- `{name}`" + (f" — {details}" if details else ""))
        for heading, items in sorted(families.items()):
            lines += [f"### {heading.capitalize()}", "", *items, ""]
    lines += ["## API cross-reference", "",
              "The [machine-readable census](FeatureCoverage.json) records feature-data interfaces, selection tokens, enum provenance, and creation member pages.",
              "A candidate link records that the help associates an interface with the member.",
              "The extract omits the enum pages. The census uses installed interop enum values for these sources.", "",
              "| API member | Link status | Candidate feature types |", "| --- | --- | --- |"]
    for name, member in report["creation_members"].items():
        candidates = ", ".join(f"`{candidate}`" for candidate in member["type_candidates"])
        lines.append(f"| `{name}` | {member['link_status']} | {candidates} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Inventory SOLIDWORKS feature types and registry recipes")
    add_reference_options(parser)
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    report = census(*references(args.api_docs, args.swconst))
    write_json(args.output / "FeatureCoverage.json", report)
    (args.output / "FeatureCoverage.md").write_text(markdown(report), encoding="utf-8", newline="\n")
    print(json.dumps({key: report[key] for key in ("before", "after")}, sort_keys=True))


if __name__ == "__main__":
    main()
