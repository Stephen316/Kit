"""Compile an independent annular model to resolved EOF and read it back with #121."""

import argparse
import base64
from dataclasses import dataclass, replace
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from VerifyBlindBossRecords import make_model
from AnnularResolved import AnnularProfileInput, AnnularTerminalInput, build_cold_annular_resolved
from BossBase import BossBaseState, FeatureInstant, FeatureRelease
from BossOwners import BuildBossOwners, ConfigClocks, SystemClocks, KMemberIds
from ChooserAliases import SelectedWallFace
from CmgrInherited import ArchiveFeature, KBuildVersion
from ConfigAtomManager import BossAtomBody
from DistanceDisplay import CircularDepthDisplay
from FreshBossConfig import FixtureCfgPrefs
from HeaderTail import HeaderBounds
from OrdinaryConfig import BuildOrdinaryConfig
from PrimaryChooser import BodyEnclosure, CompanionSelection, HistoricalContext, HistoricalDocument
from ProfileFraming import PrincipalSupport, ProfileSave
from RadialPresentation import AnnularLabelIntent
from RadialValues import RadialDriver
from SketchGeometry import AnnularGeometry
from TerminalSequence import PartitionHistory, require_original_end_properties
from VerifyDistanceDisplay import DRAFT as DEPTH_DRAFT
from VerifyRadialParents import DRAFT as RADIAL_DRAFT
from VerifyRadialValues import reject
from VerifySketchGeometry import digest, require
from Display.EndOwner import EndProps
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Cmgr import Stamp


@dataclass(frozen=True)
class AuthoredInputs:
    owners: object
    system: object
    config: object
    profile: AnnularProfileInput
    terminal: AnnularTerminalInput


def authored_inputs(geometry, depth_mm, model=None, title=None):
    if model is not None and (geometry is not model.geometry or depth_mm != model.depth_mm):
        raise ValueError("the supplied geometry and depth must come from the actual fresh model")
    name = "Generated band" if model is None else model.boss_name
    depth_name = "Axial extent" if model is None else model.depth_name
    profile_name = "Nonfixture rings" if model is None else model.profile_name
    intent = make_model(71, 52, name, depth_name, depth_mm, 101, geometry)
    part = ArchiveNode(RuntimeClass("moPart_c", 1), {})
    front = ArchiveNode(RuntimeClass("moRefPlane_c", 1), {"f08": 2})
    intent.profile.FieldsValue.update(owner=part, datum=front)
    release = FeatureRelease(19000, 2026306, 5, 2, 370108)
    reference = 1800000001
    instant = FeatureInstant(reference + 5, 927314)
    profile_state = ProfileSave(intent.profile, profile_name, release, (19000, 2026306), 147, instant, 0.0, True)
    support = PrincipalSupport(intent.profile, front, part, reference, 131)
    drivers = tuple(RadialDriver(arc, name) for arc, name in zip(geometry.arcs, ("Outer", "Inner"), strict=True))
    if model is not None:
        drivers = model.drivers
    labels = tuple(AnnularLabelIntent(arc, text, 0) for arc, text in zip(
        geometry.arcs, ((0.027875, 0.012, 0.0), (-0.01925, 0.024125, -0.000625)), strict=True))
    profile = AnnularProfileInput(profile_state, support, drivers, labels, RADIAL_DRAFT, 221)
    base = BossBaseState(intent, intent.profile, release, (19000, 2026306), 151, instant, 0.0, True)
    document = HistoricalDocument(title or "Authored bands", "Default", reference if title else reference - 5)
    historical = HistoricalContext(document, intent, intent.output_atom, reference + 1)
    selections = tuple(SelectedWallFace(arc, (arc, "end", None, "start", None)) for arc in intent.contours)
    history = PartitionHistory(intent, intent.output_atom, 3, 73)
    cx, cy = geometry.center_m
    radius = geometry.outer_radius_m
    bounds = HeaderBounds((cx - radius, cy - radius, 0.0), (cx + radius, cy + radius, depth_mm / 1000))
    enclosure = BodyEnclosure(intent.output_atom, bounds.Minimum, bounds.Maximum)
    presentation = CircularDepthDisplay(intent, intent.profile, 230, (16.25, 9.125, 0.0), 0.004125)
    terminal = AnnularTerminalInput(intent, base, history, document, historical, selections, enclosure,
                                  CompanionSelection(intent, intent.output_atom, selections), presentation, DEPTH_DRAFT, False if model is None else model.merge_request)
    clocks = ConfigClocks(GeometryStamp=193, DocumentUpdateStamp=211, BodyStamp=221,
                          SketchBlock=Stamp(instant.filetime()[0], instant.filetime()[1]),
                          ExplodedView=Stamp(instant.filetime()[0], instant.filetime()[1]))
    times = SystemClocks(Members={key: ArchiveFeature(101 + key, 19000, KBuildVersion, clocks.SketchBlock) for key in KMemberIds},
                         FrontTime=reference, RightTime=reference + 2, OriginTime=reference + 3, OriginState=105)
    target = SimpleNamespace(Atom=BossAtomBody(71, 509), Bounds=bounds, Profile=SimpleNamespace(
        Attachment=SimpleNamespace(DatumId=2, DatumTime=reference, OriginTime=reference + 3),
        Feature=SimpleNamespace(TreeId=52)))
    prefs = FixtureCfgPrefs("metric")
    if title is not None:
        prefs = replace(prefs, Title=title)
    owners = BuildBossOwners(target, prefs, clocks, times)
    if model is None:
        config = BuildOrdinaryConfig(KConfigGen, owners.Config)
    else:
        from AnnularConfig import build_annular_config
        config = build_annular_config(KConfigGen, owners.Config, model)
    part_object, = (index for index, name in config.Framed.State.Objects if name == "moPart_c")
    system = replace(owners.System, Origin=replace(owners.System.Origin, PartObject=part_object),
                     LateFolders=replace(owners.System.LateFolders, Environment=config.Scene.Environment))
    return AuthoredInputs(owners, system, config, profile, terminal)


def compile_candidate(radii=(0.0195, 0.00825), depth_mm=17.375):
    geometry = AnnularGeometry((-0.013625, 0.006125), *radii)
    built = authored_inputs(geometry, depth_mm)
    config, system, profile, terminal = built.config, built.system, built.profile, built.terminal
    reference = profile.support.reference_time
    result = build_cold_annular_resolved(KConfigGen, config.Framed.State, system, config.History.Atom, profile, terminal)
    foreign = replace(config.History.Atom, Body=BossAtomBody(70, 509))
    reject(lambda: build_cold_annular_resolved(KConfigGen, config.Framed.State, system, foreign, profile, terminal),
           "actual configured output identifier")
    mismatch = replace(profile, support=replace(profile.support, reference_time=reference + 1))
    reject(lambda: build_cold_annular_resolved(KConfigGen, config.Framed.State, system, config.History.Atom, mismatch, terminal),
           "same declared Front-plane clock")
    reject(lambda: require_original_end_properties(EndProps(0, 0, 17, 0, 0)), "delete_initial_face")
    return result, config.Framed.Data, geometry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", required=True, type=Path)
    args = parser.parse_args()
    script = Path(__file__).with_name("ReadColdAnnularResolved121.py")
    results = []
    for radii, depth in (((0.0195, 0.00825), 17.375), ((0.024625, 0.011375), 18.625)):
        candidate, config, geometry = compile_candidate(radii, depth)
        incoming = {"config": base64.b64encode(config).decode(),
                    "resolved": base64.b64encode(candidate.framed.Data).decode()}
        report = json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(script), str(args.reader)],
                                                      input=json.dumps(incoming).encode(), timeout=45))
        result = report["result"]
        require(result["sha256"] == digest(candidate.framed.Data) and result["roots"] == 19
                and result["allocated"] == [candidate.profile_object, candidate.sketch_object, candidate.boss_object]
                and (result["profile_id"], result["boss_id"], result["depth_mm"], result["merge"]) == (52, 71, depth, 0)
                and result["radii"] == [["Outer", geometry.arcs[0].radius_m], ["Inner", geometry.arcs[1].radius_m]],
                "new case did not cold-read its own editable annular Model")
        results.append(report)
    print(json.dumps(results, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
