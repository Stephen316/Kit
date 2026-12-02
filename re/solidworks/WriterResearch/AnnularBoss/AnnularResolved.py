"""Compose a cold ordinary annular ResolvedFeatures stream from declared model values."""

from dataclasses import dataclass

from BlindBossRecords import ATOM_CLASS, AnnularBossIntent, require_alias, require_intent
from BossBase import BossBaseState
from ChooserAliases import SelectedWallFace
from ConfigAtomManager import ConfigAtomBinding
from ConfigResolvedFraming import FramedArchive
from Display.Compose import DisplayDraft
from Display.EndOwner import EncodeFreshProps
from DistanceDisplay import CircularDepthDisplay
from EmptyContourCaches import AnnularCacheState
from FixedCentre import FixedCentre
from LocalComponent import KPartClass
from OrdinaryResolved import BeginOrdinaryResolved, ResolvedSystem
from PartArchive import PartArchiveState
from PrimaryChooser import BodyEnclosure, CompanionSelection, HistoricalContext, HistoricalDocument
from ProfileFraming import PrincipalSupport, ProfileSave, write_annular_profile
from RadialPresentation import AnnularLabelIntent, RadialDraft
from RadialValues import RadialDriver
from ResolvedPrincipal import KPlaneClass
from TerminalSequence import PartitionHistory, compose_boss_feature
from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds


@dataclass(frozen=True)
class AnnularProfileInput:
    save: ProfileSave
    support: PrincipalSupport
    drivers: tuple[RadialDriver, RadialDriver]
    labels: tuple[AnnularLabelIntent, AnnularLabelIntent]
    draft: RadialDraft
    first_dimension_id: int


@dataclass(frozen=True)
class AnnularTerminalInput:
    intent: AnnularBossIntent
    base: BossBaseState
    history: PartitionHistory
    document: HistoricalDocument
    historical: HistoricalContext
    selections: tuple[SelectedWallFace, SelectedWallFace]
    enclosure: BodyEnclosure
    companion: CompanionSelection
    presentation: CircularDepthDisplay
    draft: DisplayDraft
    merge_requested: bool


@dataclass(frozen=True)
class ColdAnnularResolved:
    framed: FramedArchive
    profile_object: int
    sketch_object: int
    boss_object: int


def build_cold_annular_resolved(generation: int, config_state: PartArchiveState, system: ResolvedSystem,
                                configured_atom: ConfigAtomBinding, profile: AnnularProfileInput,
                                terminal: AnnularTerminalInput) -> ColdAnnularResolved:
    """Build whole cold stream. Original archive reconstruction still requires end-state admission."""
    if (type(profile) is not AnnularProfileInput or type(terminal) is not AnnularTerminalInput
            or type(config_state) is not PartArchiveState or type(system) is not ResolvedSystem
            or type(configured_atom) is not ConfigAtomBinding):
        raise ValueError("cold annular generation requires typed profile and terminal input")
    intent = terminal.intent
    require_intent(generation, intent)
    if (configured_atom.Body.FeatureId != intent.feature_id
            or configured_atom.AtomId != intent.output_atom.FieldsValue["f140"]):
        raise ValueError("cold annular Boss requires its actual configured output identifier")
    owner_ids = tuple(plane.TreeId for plane in system.Planes)
    if owner_ids != (2, 3, 4) or profile.support.datum.FieldsValue.get("f08") != 2:
        raise ValueError("the full cold annular route requires the actual Front-plane support")
    if profile.support.reference_time != system.Origin.SupportTime:
        raise ValueError("cold profile and Origin must reference the same declared Front-plane clock")
    writer, origin = BeginOrdinaryResolved(generation, config_state, system)
    part_object, = (index for index, name in writer.objects.items() if name == KPartClass)
    plane_objects = sorted(index for index, name in writer.objects.items() if name == KPlaneClass)
    if len(plane_objects) != len(owner_ids):
        raise ValueError("resolved defaults did not allocate the three principal datum objects")
    datum_object = plane_objects[0]
    require_alias(writer, configured_atom.ObjectIndex, ATOM_CLASS)
    geometry = intent.sketch
    profile_object, sketch_object = write_annular_profile(
        writer, generation, intent, origin.SketchObject, profile.save, profile.support, part_object, datum_object,
        profile.drivers, PersistentIds(profile.first_dimension_id), FixedCentre(geometry.points[0]), profile.labels,
        profile.draft, AnnularCacheState(geometry),
    )
    boss_object = writer.next_index + 1
    tail = compose_boss_feature(
        writer, generation, intent, profile_object, configured_atom.ObjectIndex, terminal.base, terminal.history,
        terminal.document, terminal.historical, terminal.selections, terminal.enclosure, terminal.companion,
        terminal.presentation, terminal.draft, merge_requested=terminal.merge_requested, entry_count=19,
    )
    # This constructor is scoped to the fresh ordinary solid, so original saved options cannot be passed through it.
    writer.raw(tail.before_end_properties + EncodeFreshProps(Generation=generation) + tail.after_end_properties)
    writer.SetNextIndex(tail.next_archive_index)
    writer.classes.update(tail.classes)
    writer.objects.update(tail.objects)
    return ColdAnnularResolved(FramedArchive(writer.build(), writer.Snapshot()), profile_object, sketch_object, boss_object)
