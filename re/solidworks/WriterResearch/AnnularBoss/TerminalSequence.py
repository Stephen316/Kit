"""Compose the proved ordinary terminal annular Boss spans on one archive map."""

from dataclasses import dataclass, replace
from struct import pack

from BlindBossRecords import (
    ATOM_CLASS, KBossClass, require_alias, require_intent, write_blind_end_prefix, write_boss_profile_prefix,
    write_output_roster,
)
from BossBase import write_boss_base
from BossEndOpen import KMarkClass
from Display.EndOwner import EncodeBossReturn, EndProps, KBlindEndClass
from DistanceDisplay import write_circular_depth_display, write_circular_end_start
from PartArchive import PartArchiveWriter
from PrimaryChooser import write_primary_and_companion
from RadialValues import require_compact_capacity
from Resolved.EndMap import EncodeResolvedEnd


@dataclass(frozen=True)
class PartitionHistory:
    boss: object
    atom: object
    activation_id: int
    selected_id: int


def require_history(intent, history):
    if type(history) is not PartitionHistory or history.boss is not intent or history.atom is not intent.output_atom:
        raise ValueError("partition history must belong to the actual Boss and configured output")
    if (type(history.activation_id) is not int or type(history.selected_id) is not int
            or not 0 < history.activation_id < history.selected_id <= 0x7FFFFFFF):
        raise ValueError("partition history requires a positive selected mark and earlier activation")


def write_partition_end_bridge(writer, generation, intent, boss_object, atom_object, history):
    """Write the bounded ordinary rollback marker and direct blind end entry."""
    require_intent(generation, intent)
    require_history(intent, history)
    require_alias(writer, boss_object, KBossClass)
    require_alias(writer, atom_object, ATOM_CLASS)
    if KMarkClass not in writer.classes or KBlindEndClass in writer.classes:
        raise ValueError("partition bridge requires the existing marker class and first blind end")
    require_compact_capacity(writer, {KMarkClass, KBlindEndClass}, 2)
    # f4c8 has already been filed by the chooser before this bounded bridge.
    writer.raw(pack("<3i", 0, 0, 1))
    writer.begin_object(KMarkClass, 1)
    marker = writer.next_index - 1
    writer.i32(history.selected_id)
    writer.raw(pack("<13i3Hi", *(0,) * 17))
    write_blind_end_prefix(writer, generation, intent)
    return marker, writer.next_index - 1


@dataclass(frozen=True)
class TerminalSequence:
    before_end_properties: bytes
    after_end_properties: bytes
    next_archive_index: int
    classes: tuple[tuple[str, int], ...]
    objects: tuple[tuple[int, str], ...]
    mark_object: int
    end_object: int
    display_objects: tuple[int, ...]
    start_object: int

    @property
    def missing_end_properties(self):
        return EndProps._fields


def unresolved_end_properties(values):
    """Identify the original signed property fields that a zero constructor cannot preserve."""
    if type(values) is not EndProps or any(type(value) is not int or not -(1 << 31) <= value < (1 << 31)
                                           for value in values):
        raise ValueError("original end properties require the five exact signed source fields")
    return tuple(name for name, value in zip(EndProps._fields, values, strict=True) if value != 0)


def require_original_end_properties(values):
    unresolved = unresolved_end_properties(values)
    if unresolved:
        raise ValueError(f"original end properties cannot be generated: {', '.join(unresolved)}")


def fork_archive(writer):
    result = PartArchiveWriter()
    result.SetNextIndex(writer.next_index)
    result.classes.update(writer.classes)
    result.objects.update(writer.objects)
    return result


def compose_terminal_sequence(writer, generation, intent, boss_object, atom_object, history, document, historical,
                              selections, enclosure, companion, presentation, draft, *, merge_requested, entry_count):
    """Generate bounded file fragments, preserving the unresolved five-word seam."""
    require_intent(generation, intent)
    require_history(intent, history)
    require_alias(writer, boss_object, KBossClass)
    require_alias(writer, atom_object, ATOM_CLASS)
    after = EncodeBossReturn(Generation=generation) + EncodeResolvedEnd(Generation=generation, EntryCount=entry_count)
    working = fork_archive(writer)
    atom = intent.output_atom
    write_output_roster(working, generation, intent, atom, atom_object)
    write_primary_and_companion(working, generation, intent, boss_object, atom, atom_object, document, historical,
                                selections, enclosure, companion)
    mark, end = write_partition_end_bridge(working, generation, intent, boss_object, atom_object, history)
    display = write_circular_depth_display(working, generation, intent, presentation, draft)
    start = write_circular_end_start(working, generation, intent, intent.profile, end, merge_requested=merge_requested)
    return TerminalSequence(working.build(), after, working.next_index, tuple(working.classes.items()),
                            tuple(working.objects.items()), mark, end, display, start)


def compose_boss_feature(writer, generation, intent, profile_object, atom_object, base, history, document, historical,
                         selections, enclosure, companion, presentation, draft, *, merge_requested, entry_count):
    """Start at the Boss definition and stop at the separately reported end-property seam."""
    working = fork_archive(writer)
    write_boss_profile_prefix(working, generation, intent, intent.profile, profile_object)
    boss_object = working.next_index - 2
    write_boss_base(working, generation, intent, boss_object, profile_object, base)
    tail = compose_terminal_sequence(working, generation, intent, boss_object, atom_object, history, document,
                                     historical, selections, enclosure, companion, presentation, draft,
                                     merge_requested=merge_requested, entry_count=entry_count)
    return replace(tail, before_end_properties=working.build() + tail.before_end_properties)
