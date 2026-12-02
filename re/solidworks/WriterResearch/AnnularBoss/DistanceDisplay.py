"""Generate bounded ordinary Front circular Boss distance display records."""

from dataclasses import dataclass
from math import isfinite
from struct import calcsize, pack

from BlindBossRecords import KNameClass, PARAM_CLASS, require_intent
from BlindDimension import DimGeometry, EmitGeometry, KClassName, KRetainCount, WriteDistMut
from Display.Compose import KDisplayClass, KDisplayMode
from Display.EndOwner import KBlindEndClass, KFromEndClass, KFromEndSchema, KSketchPlane, KSurfaceLists
from Display.Opening import EncodeOpening
from DisplayBaseFields import EncodeBaseEnd, EncodeBaseOpts, KOverrideLabels
from DisplayBaseHead import EncodeBaseHead
from DisplayCache import EncodeBossCache
from DisplayFavorite import KFavoriteClass, WriteFavorMut
from DisplayHandle import KHandleClass, WriteHandleMut
from DisplayReturn import EncodeDistReturn
from DisplayStyle import EncodeBlindBossDisplayAfterStyle, EncodeBlindBossDisplayStyle
from DisplayTail import EncodeBossTail
from RadialValues import require_compact_capacity
from convert.adapters.solidworks.Container.Archive import EncodeNull, EncodeString
from interchange.geometry.Models.Transform import Transform
from interchange.geometry.Models.VectorSpace import SpaceVector


@dataclass(frozen=True)
class CircularDepthDisplay:
    boss: object
    support: object
    dimension_id: int
    anchor_mm: tuple[float, float, float]
    witness_metres: float


def write_circular_depth_display(writer, generation, intent, presentation, draft):
    require_intent(generation, intent)
    if (type(presentation) is not CircularDepthDisplay or presentation.boss is not intent
            or presentation.support is not intent.profile):
        raise ValueError("depth display must belong to the actual Boss and profile")
    if (type(presentation.anchor_mm) is not tuple or len(presentation.anchor_mm) != 3
            or not all(type(value) is float and isfinite(value) for value in presentation.anchor_mm)
            or presentation.anchor_mm[2] != 0.0
            or type(presentation.witness_metres) is not float or not isfinite(presentation.witness_metres)
            or type(presentation.dimension_id) is not int or not 0 <= presentation.dimension_id <= 0x7FFFFFFF):
        raise ValueError("expected a finite Front-plane distance anchor, witness and persistent dimension id")
    if (draft.ArrowHead, draft.Precision, draft.AltPrecision, draft.Standard) != (1, 2, 2, 0):
        raise ValueError("expected witnessed circular distance draft settings")
    created = {KDisplayClass, KHandleClass, KClassName}
    existing = {PARAM_CLASS, KNameClass, KFavoriteClass}
    if not created.isdisjoint(writer.classes) or not existing.issubset(writer.classes):
        raise ValueError("expected first display and preallocated length, name and favorite classes")
    require_compact_capacity(writer, created | existing, 6)
    x_axis = SpaceVector(1.0, 0.0, 0.0)
    normal = SpaceVector(0.0, 0.0, 1.0)
    geometry = DimGeometry(Transform(SpaceVector(*presentation.anchor_mm), x_axis,
                                    SpaceVector(0.0, 0.0, -1.0), SpaceVector(0.0, 1.0, 0.0)),
                           normal, x_axis, False)
    EmitGeometry(geometry, intent.depth_mm / 1000)
    lane = dict(Generation=generation, DisplayMode=KDisplayMode, ConditionOne=False)
    opening = (EncodeOpening(**lane) + EncodeBlindBossDisplayStyle(**lane)
               + EncodeBlindBossDisplayAfterStyle(**lane, HandleCount=1))
    placement = EncodeBossTail(**lane, Geometry=geometry, DepthMm=intent.depth_mm,
                               WitnessMetres=presentation.witness_metres, ArrowHead=0,
                               Precision=draft.Precision, AltPrecision=draft.AltPrecision)
    cache = EncodeBossCache(intent.depth_mm / 1000, **lane)
    common_opts = EncodeBaseOpts(draft.Preferences, 4, draft.ExtendLeader, draft.SplitDual, **lane)
    standard_field = len(EncodeString("")) * KOverrideLabels + calcsize("<2Hi")
    circular_opts = common_opts[:standard_field] + pack("<I", draft.Standard) + common_opts[standard_field + 4:]
    close = (EncodeBaseHead(draft.Preferences, draft.Alignment, **lane) + circular_opts
             + EncodeBaseEnd(**lane) + EncodeDistReturn(**lane))
    writer.begin_object(KDisplayClass, 1)
    display = writer.next_index - 1
    writer.raw(opening)
    handle = WriteHandleMut(writer, Generation=generation, ConditionOne=False)
    dimension = WriteDistMut(writer, Generation=generation, ConditionOne=False,
                             DimensionId=presentation.dimension_id, RetainCount=KRetainCount,
                             NameValue=intent.depth_name, DepthMm=intent.depth_mm, Geometry=geometry)
    # The curve route owns its two arrow fields before the common placement body.
    writer.raw(pack("<2H", draft.ArrowHead, draft.ArrowHead) + placement[4:])
    writer.raw(cache)
    favorite = WriteFavorMut(writer, **lane)
    writer.raw(close)
    return display, handle, dimension, favorite


def write_circular_end_start(writer, generation, intent, support, end_object, *, merge_requested):
    """Close the display and allocate its parent's ordinary sketch-plane start."""
    require_intent(generation, intent)
    next_slot = writer.next_index
    if support is not intent.profile or end_object != next_slot - 10 or writer.objects.get(end_object) != KBlindEndClass:
        raise ValueError("start wrapper requires the actual profile and owning end specification")
    if type(merge_requested) is not bool:
        raise ValueError("start wrapper requires the authored merge request")
    expected_classes = {KBlindEndClass: next_slot - 11, KDisplayClass: next_slot - 9,
                        KHandleClass: next_slot - 7, KClassName: next_slot - 5}
    if (KFromEndClass in writer.classes or any(writer.classes.get(name) != index for name, index in expected_classes.items())
            or writer.objects.get(next_slot - 1) != KFavoriteClass):
        raise ValueError("start wrapper requires the completed first circular distance display allocation")
    require_compact_capacity(writer, {KFromEndClass}, 1)
    null = EncodeNull()
    writer.raw(null + pack("<BHBHd6i", *KSurfaceLists, 0.0, *(0,) * 6) + null * 2
               + pack("<4i2H3i", *(0,) * 6, merge_requested, 0, 0))
    writer.begin_object(KFromEndClass, KFromEndSchema)
    writer.i32(KSketchPlane)
    return writer.next_index - 1
