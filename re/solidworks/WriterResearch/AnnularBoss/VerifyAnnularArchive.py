"""Exercise the fresh SDK model through the linked part container and a separate typed reader."""

from hashlib import sha256
import json
from math import isclose, pi
from pathlib import Path
import sys
import argparse

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[3] / "src")]

from AnnularArchive import envelope_annular
from AnnularConfig import calc_annular_mass
from AnnularModel import prepare_annular_model
from AnnularResolved import build_cold_annular_resolved
from CmgrExternal import ExternalFile
from FreshPartMetadata import DefaultNames, KDefaultEdits, MakeDefinition, DefinitionContext
from HeaderLogs import HeaderLogState, KDefaultIds, RevisionLog
from JournalAttach import JournalAttach
from VerifyAnnularModel import authored
from VerifyColdAnnularResolved import authored_inputs
from VerifySketchGeometry import require
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Definition import ViewRecord
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from interchange.document.Models.DocumentModel import CadDocument


def construct(document, title):
    model = prepare_annular_model(CadDocument.from_json(document.to_json()), merge_request=False)
    built = authored_inputs(model.geometry, model.depth_mm, model, title)
    state = built.owners.Config
    config = built.config
    resolved = build_cold_annular_resolved(KConfigGen, config.Framed.State, built.system,
                                           config.History.Atom, built.profile, built.terminal)
    created = built.profile.support.reference_time
    time = built.terminal.base.feature_time.unix_seconds
    file = ExternalFile("", title, created, 0, "Default")
    names = DefaultNames(built.system)
    logs = HeaderLogState("Independent annular model",
        (RevisionLog(0, title, created, ()),
         *(RevisionLog(key, names[key], created, (created,) if key in KDefaultEdits else ())
           for key in KDefaultIds[1:]),
         RevisionLog(52, model.profile_name, time, (time,)),
         RevisionLog(71, model.boss_name, time, (time,))),
        created, 72, state.First.Model.Updates.Entries[0][0])
    zero = (0.0, 0.0, 0.0)
    identity = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    mass = calc_annular_mass(model, state.First.DensityKgM3)
    front = ViewRecord(identity, zero, 1.0, 0, mass.CentroidM, 1.0, 0, 3, 1, -1.0, "", True)
    inactive = ViewRecord((), zero, 1.0, 0, zero, 1.0, 0, 65535, 0, -1.0, "")
    definition = MakeDefinition(logs.UserName,
        DefinitionContext(Camera=(0.0, 0.0, 0.0, 1.0), Views=(front, inactive, inactive), Journal=JournalAttach("", 0, 0), TerminalValue=0.0),
        state.First.Visual)
    blob = envelope_annular(model, state, config, resolved, built.terminal, logs, definition, file, time + 1)
    return blob, model, mass


def verify(document, path):
    blob, model, mass = construct(document, path.stem)
    archive = SldprtArchive.FromBytes(blob, path)
    link = ReadNativeLink(archive, 0, ReadSource=True)
    report = link.ResolvedValue.ReportValue
    require(report["completed"] and not report["missing_schemas"] and not report["provisional_schemas"],
            "the envelope did not reach typed EOF against its real header and manager")
    profile, boss = link.ResolvedValue.RootsValue[-2:]
    end = boss.FieldsValue["f818"]
    require(profile.FieldsValue["f08"] == 52 and boss.FieldsValue["f08"] == 71
            and end.FieldsValue["f128"] == int(model.merge_request), "typed Boss ownership differs")
    root_fields = link.ConfigValue.RootValue.FieldsValue
    cache, = root_fields["f1628"]
    association, = cache["f08"]
    properties = cache["f18"]
    actual_volume = properties["f10"]
    radii = [entity.geometry.radius / 1000 for entity in document.sketches[0].entities[1:]]
    expected_volume = pi * (radii[1] ** 2 - radii[0] ** 2) * model.depth_mm / 1000
    require(association == {"atom": 101, "v": 221, "d": 1320.0} and root_fields["f1638"] == 0
            and isclose(actual_volume, expected_volume, rel_tol=1e-14)
            and properties["f18"] == mass.MassKg
            and tuple(properties[key] for key in ("f20", "f28", "f30")) == mass.CentroidM
            and tuple(properties[key] for key in ("f38", "f40", "f48")) == mass.MomentXyzKgM2,
            "typed configuration mass properties did not bind the generated atom and dimensions")
    path.write_bytes(blob)
    return {"archive_sha256": sha256(blob).hexdigest(), "members": sorted(archive.streams),
            "roots": len(link.ResolvedValue.RootsValue), "volume_m3": mass.VolumeM3,
            "centroid_m": mass.CentroidM, "depth_mm": model.depth_mm}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir()
    case = verify(authored(), args.output / "FreshAnnular.sldprt")
    edited = verify(authored(19.25, 16.125), args.output / "LargerAnnular.sldprt")
    require(case["volume_m3"] < edited["volume_m3"] and case["archive_sha256"] != edited["archive_sha256"],
            "authored geometry edits must reach the complete linked graph")
    print(json.dumps({"base": case, "edited": edited}, sort_keys=True))
