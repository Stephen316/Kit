"""Generate one untapered XY circular ProfilePlane extrusion and its saved snapshot."""

from dataclasses import dataclass, replace
from math import isclose, pi
from sys import float_info
from uuid import UUID, uuid4, uuid5

from Snapshot import assemble_topology, tag_snapshot
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.FaceNode import FaceNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.EmitJournal import EmitJournal
from convert.Formats.Fusion.BrepCodec.Models.FeatureTag import FeatureTag
from convert.Formats.Fusion.BrepCodec.Journal.ReadJournal import ReadJournal
from convert.Formats.Fusion.DocumentCodec.Auxiliary.Snapshots.EmitSnapPart import EmitSnapPart
from convert.Formats.Fusion.DocumentCodec.BuildBodyPart import BuildBodyPart
from convert.Formats.Fusion.DocumentCodec.DraftDesign import DraftDesign
from convert.Formats.Fusion.DocumentCodec.Materials.BuildMatPart import BuildMatPart
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSnap import DocumentSnap
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec
from convert.Formats.Fusion.DocumentCodec.PackDocument import PackDocument
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Design.PartNodes import PartScope
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Model.CircleCurve import CircleCurve
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Model.ExtrudeSpec import ExtrudeSpec
from convert.Formats.Fusion.DocumentCodec.Records.EmitDesign import EmitDesign
from convert.Formats.Fusion.GeometryCodec.CylinderBody import CylinderBody


@dataclass(frozen=True)
class Request:
    title: str
    x_mm: float
    y_mm: float
    radius_mm: float
    along_mm: float
    against_mm: float

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip() or not self.title.isprintable():
            raise ValueError("A printable part title is required")
        quantities = self.x_mm, self.y_mm, self.radius_mm, self.along_mm, self.against_mm
        if any(type(value) not in (int, float) or not -float_info.max <= value <= float_info.max for value in quantities):
            raise ValueError("Circle center, radius and distances require finite millimeter values")
        if min(self.radius_mm, self.along_mm, self.against_mm) <= 0:
            raise ValueError("Radius and both independent distances must be positive")
        if self.along_mm == self.against_mm:
            raise ValueError("The research envelope requires unequal TwoSides distances")

    def design_spec(self):
        profile = (CircleCurve((self.x_mm, self.y_mm), self.radius_mm),)
        feature = ExtrudeSpec(
            profile,
            self.along_mm,
            Extent="two",
            AgainstMm=self.against_mm,
            SketchName="Circle sketch",
            FeatureName="Circular two-sided extrusion",
        )
        return DocumentSpec(
            self.title, "length", self.along_mm, ProfileKind="part", Features=(feature,)
        )

    def cylinder(self):
        return CylinderBody(
            self.radius_mm,
            self.along_mm + self.against_mm,
            (self.x_mm, self.y_mm, -self.against_mm),
        )


def span_tags(design, journal):
    (circle,) = (
        record
        for record in design.Records
        if record.IsPrimary and record.ObjectId == design.Roles["f1_curve0"]
    )
    fields = {field.FieldName: field.Value for field in circle.Frame.Metadata}
    curve_tag = fields["crv_primary_id"]
    if fields["crv_secondary_id"] != 0:
        raise ValueError("Generated circle must have one unsplit curve identity")
    (side,) = (
        tag for tag in journal.Entities
        if isinstance(tag, TagAttrib)
        and isinstance(owner := journal.Entities[tag.Links.OwnerRef], FaceNode)
        and isinstance(journal.Entities[owner.Surface], ConeNode)
    )
    operations = tuple(operation for group in side.Groups for operation in group.OperationIds)
    (primary,) = {group.PrimaryId for group in side.Groups}
    if len(operations) != 2 or len(set(operations)) != 2:
        raise ValueError("Expected distinct generated side operation IDs")
    return curve_tag, operations, primary


def bind_snapshot(author, roots):
    if len(roots) != 3 or len(set(roots)) != 3 or min(roots) <= 0:
        raise ValueError("Saved snapshot requires three distinct positive owner IDs")
    ref = author.Reference
    link = {
        ("component", "rCacheBodies"): ref("cache_bodies"),
        ("cache_bodies", "rBRepSerializer"): ref("cache_serializer"),
        ("cache_serializer", "rBodies"): ref("cache_bodies"),
        ("cache_serializer", "topEntityPIDGenerator"): ref("passive_ids"),
        ("f1_feature", "rExtrudeToolBody"): ref("f1_tool"),
        ("f1_feature", "profileDataRefs"): [ref("f1_profile")],
        ("f1_profile", "dataRefs"): [ref("f1_region")],
    }
    if any(author.FindEntity(role).FieldValues.get(field) != target
           for (role, field), target in link.items()):
        raise ValueError("Generated snapshot owner graph disagrees")
    part_id = uuid5(UUID(author.AssetId), f"kit:fusion:circular-span-snapshot:{author.ComponentId}")
    part_name = f"BREP.{part_id}.smb"
    for role, root in zip(("span_solid_cache", "span_profile_cache"), roots[:2], strict=True):
        author.Allocate(
            role,
            "ETCachedTopology",
            Fields={"cachedEntityId": root, "scope": PartScope(author), "progenitor": None},
        )
    author.Change("cache_serializer", partName=part_name)
    author.Change(
        "passive_ids",
        nextId=max(roots) + 1,
        scanOrderIndex=list(roots),
        addressOfTopEntities=[0] * len(roots),
    )
    author.Change("f1_tool", toolbodyCaches=[ref("span_solid_cache")])
    author.Change("f1_region", caches=[ref("span_profile_cache")])
    author.Change("f1_sketch", bodyId=roots[2])
    return f"Breps.BlobParts/{part_name}"


def align_live_surface_roles(journal, request, curve_tag, operations):
    entities = journal.Entities
    center = request.x_mm / 10, request.y_mm / 10
    expected = ((-request.against_mm / 10, f"-{curve_tag}"), (request.along_mm / 10, "-1"))
    changed_caps, changed_rims = set(), set()
    adjusted = []

    def station(value):
        matches = [i for i, (level, _) in enumerate(expected) if isclose(value, level, rel_tol=0, abs_tol=1e-10)]
        if len(matches) != 1:
            raise ValueError("Generated geometry has no unique cap station")
        return matches[0]

    for entity in entities:
        if isinstance(entity, PlaneNode):
            role = station(entity.OriginCm[2])
            if role in changed_caps:
                raise ValueError("Generated geometry has a duplicate cap plane")
            changed_caps.add(role)
            entity = replace(entity, OriginCm=(*center, entity.OriginCm[2]))
        elif isinstance(entity, ConeNode):
            entity = replace(entity, OriginCm=(*center, 0.0))
        elif isinstance(entity, TagAttrib) and isinstance(owner := entities[entity.Links.OwnerRef], EdgeNode):
            carrier = entities[owner.CurveRef]
            if not isinstance(carrier, EllipseNode):
                raise ValueError("Generated far rim must use a complete circle")
            role = station(carrier.OriginCm[2])
            if role in changed_rims or entity.Groups != (FeatureTag(expected[role][1], operations[:1]),):
                raise ValueError("Generated far rim has unexpected initial ownership")
            changed_rims.add(role)
            if role == 0:
                entity = replace(entity, Groups=(FeatureTag("-1", operations[:1]),))
        adjusted.append(entity)
    if (
        changed_caps != {0, 1}
        or changed_rims != {0, 1}
        or sum(isinstance(value, EdgeNode) for value in entities) != 2
        or sum(isinstance(value, ConeNode) for value in entities) != 1
    ):
        raise ValueError("Generated journal has unrecognized solid topology")
    return replace(journal, Entities=tuple(adjusted))


def set_cylinder_mass(author, request):
    r = request.radius_mm / 10
    h = (request.along_mm + request.against_mm) / 10
    x, y = request.x_mm / 10, request.y_mm / 10
    z = (request.along_mm - request.against_mm) / 20
    volume = pi * r**2 * h
    lateral = (3 * r**2 + h**2) / 12
    fields = author.FindEntity("body").FieldValues["cache"][0]["fields"]
    fields.update(
        volume=volume,
        area=2 * pi * r * (r + h),
        cog={"x": x, "y": y, "z": z},
        moi={
            "x": volume * (lateral + y**2 + z**2),
            "y": volume * (lateral + x**2 + z**2),
            "z": volume * (r**2 / 2 + x**2 + y**2),
        },
        moiOffDiag={"x": -volume * x * y, "y": -volume * x * z, "z": -volume * y * z},
    )


def generate(request):
    spec = request.design_spec()
    author = DraftDesign(spec, str(uuid4()))
    set_cylinder_mass(author, request)
    initial = EmitDesign(author)
    (body,) = BuildBodyPart(spec, initial)
    journal = ReadJournal(body.Payload)
    state = assemble_topology(request.cylinder(), journal.Stamp, journal.Header.IntWidth)
    curve_tag, operations, side = span_tags(initial, journal)
    snapshot, roots = tag_snapshot(state, curve_tag, operations, side)
    body = replace(body, Payload=EmitJournal(align_live_surface_roles(journal, request, curve_tag, operations)))
    part = DocumentSnap(bind_snapshot(author, roots), snapshot)
    design = EmitDesign(author)
    return PackDocument(
        design,
        spec.Title,
        (body, *BuildMatPart(design), EmitSnapPart(part)),
        AssetProperties=(("documentName", spec.Title),),
    )


def main():
    import argparse
    import json
    from hashlib import sha256
    from pathlib import Path

    from Verify import verify

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("unused_destination", type=Path)
    args = parser.parse_args()
    if args.unused_destination.suffix.lower() != ".f3d":
        parser.error("Destination must use an F3D extension")
    raw_request = args.request.read_bytes()
    try:
        request = Request(**json.loads(raw_request))
        payload = generate(request)
        report = verify(payload, request)
        with args.unused_destination.open("xb") as destination:
            destination.write(payload)
    except (OSError, OverflowError, TypeError, ValueError) as error:
        parser.exit(1, f"Source-free circular span generation refused: {error}\n")
    print(json.dumps({
        **report,
        "request_sha256": sha256(raw_request).hexdigest(),
        "candidate_sha256": sha256(payload).hexdigest(),
        "vendor_loadable": False,
        "application_usable": False,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
