"""Reconstruct the two ordinary model unit owners from immutable typed saved settings."""

from dataclasses import dataclass
from math import isfinite

from convert.adapters.solidworks.Archive.Bodies.BodyContext import BodyContext
from convert.adapters.solidworks.Archive.Bodies.BodyWriter import BodyWriter
from convert.adapters.solidworks.Archive.Bodies.WriteBodyMut import WriteBodyMut
from convert.adapters.solidworks.Archive.Bodies.Writing.WriteNodeMut import WriteNodeMut
from convert.adapters.solidworks.Archive.Config.Units.UnitLayouts import KUnitLayouts
from convert.adapters.solidworks.Archive.Config.Units.UnitSchemas import KUnitRowClasses, KUnitSchemas, KUnitTableClass
from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass

PART = RuntimeClass("moPart_c", 1)
INTEGER = {"i32": (-(1 << 31), (1 << 31) - 1), "u16": (0, 0xFFFF), "u8": (0, 0xFF)}


@dataclass(frozen=True)
class SavedUnitRow:
    scalars: tuple[tuple[str, int | float], ...]
    length_override: "SavedUnitRow | None" = None


@dataclass(frozen=True)
class SavedUnitTable:
    rows: tuple[SavedUnitRow, ...]


@dataclass(frozen=True)
class SavedUnitState:
    document: SavedUnitTable
    analysis: SavedUnitTable | None


def require_node(node, schema, owned, seen):
    if (type(node) is not ArchiveNode or node.ClassValue != schema or owned.get(node.IndexValue) is not node
            or id(node) in seen):
        raise ValueError(f"saved units require the actual distinct {schema.NameValue} owner")
    seen.add(id(node))


def scalar(value, kind):
    if kind == "f64":
        if type(value) is float and isfinite(value):
            return value
    elif type(value) is int and INTEGER[kind][0] <= value <= INTEGER[kind][1]:
        return value
    raise ValueError(f"invalid saved unit {kind} field")


def row_fields(index, values, include_child=False):
    row_class = KUnitRowClasses[index].NameValue
    fields = {rule.NameValue: rule.TypeValue for rule in KUnitLayouts["moUserUnits_c.Serialize"]}
    fields.update((rule.NameValue, rule.TypeValue) for rule in KUnitLayouts[row_class]
                  if rule.KindValue in ("Scalar", "Present"))
    expected = fields.keys() | ({"fb8"} if index == 0 and include_child else set())
    if values.keys() != expected or index == 3 and values["has_fb8"] != 0:
        raise ValueError("unclassified saved unit field or density override")
    return tuple((name, scalar(values[name], kind)) for name, kind in fields.items())


def capture_row(node, index, owned, seen, child=False):
    require_node(node, KUnitRowClasses[index], owned, seen)
    values = node.FieldsValue
    scalars = row_fields(index, values, include_child=True)
    override = values.get("fb8")
    if child and override is not None:
        raise ValueError("saved unit length override must be terminal")
    return SavedUnitRow(scalars, capture_row(override, 0, owned, seen, True) if override is not None else None)


def capture_table(node, owned, seen):
    require_node(node, KUnitTableClass, owned, seen)
    values = node.FieldsValue
    rows = values.get("items")
    if (values.keys() != {"n", "items"} or type(values["n"]) is not int or values["n"] != len(KUnitRowClasses)
            or type(rows) not in (tuple, list) or len(rows) != len(KUnitRowClasses)
            or any(type(row) is not dict or row.keys() != {"o"} for row in rows)):
        raise ValueError("saved units require the complete ordered sixteen-row owner")
    return SavedUnitTable(tuple(capture_row(row["o"], index, owned, seen) for index, row in enumerate(rows)))


def capture_saved_unit_state(config):
    root = config.RootValue
    report = config.ReportValue
    if (root.ClassValue != PART or config.VersionValue != 19000 or not report["completed"]
            or report["missing_schemas"] or report["provisional_schemas"]
            or "f9b8" not in root.FieldsValue or "f9c0" not in root.FieldsValue):
        raise ValueError("saved units require a complete ordinary version-19000 Config owner")
    owned = {entry.IndexValue: entry.EntryValue for entry in config.MapValue.EntriesValue}
    seen = set()
    require_node(root, PART, owned, seen)
    document = capture_table(root.FieldsValue["f9b8"], owned, seen)
    analysis = root.FieldsValue["f9c0"]
    return SavedUnitState(document, capture_table(analysis, owned, seen) if analysis is not None else None)


def make_row(row, index, seen, child=False):
    if type(row) is not SavedUnitRow or id(row) in seen or type(row.scalars) is not tuple:
        raise ValueError("saved units require distinct typed rows")
    seen.add(id(row))
    values = dict(row.scalars)
    if (len(values) != len(row.scalars) or row_fields(index, values) != row.scalars
            or (index != 0 or child) and row.length_override is not None):
        raise ValueError("invalid saved unit field roster or length override")
    if index == 0:
        values["fb8"] = (make_row(row.length_override, 0, seen, True)
                         if row.length_override is not None else None)
    return ArchiveNode(KUnitRowClasses[index], values)


def make_table(table, seen):
    if (type(table) is not SavedUnitTable or id(table) in seen or type(table.rows) is not tuple
            or len(table.rows) != len(KUnitRowClasses)):
        raise ValueError("saved units require distinct ordered sixteen-row tables")
    seen.add(id(table))
    rows = tuple({"o": make_row(row, index, seen)} for index, row in enumerate(table.rows))
    return ArchiveNode(KUnitTableClass, {"n": len(rows), "items": rows})


def make_saved_unit_owners(state):
    if type(state) is not SavedUnitState:
        raise ValueError("expected typed saved model unit state")
    seen = set()
    return (make_table(state.document, seen), make_table(state.analysis, seen) if state.analysis is not None else None)


def install_saved_unit_owners(root, state):
    if type(root) is not ArchiveNode or root.ClassValue != PART or root.IndexValue is not None:
        raise ValueError("saved units require the new generated model root")
    root.FieldsValue["f9b8"], root.FieldsValue["f9c0"] = make_saved_unit_owners(state)


def write_unit_owner(owner, seed):
    context = BodyContext(19000, KUnitLayouts, {}, KUnitSchemas)
    writer = BodyWriter(ArchiveMaps(seed.CounterValue, seed), context, WriteBodyMut)
    WriteNodeMut(writer, owner)
    return bytes(writer.OutputValue), writer.MapValue.Snapshot()
