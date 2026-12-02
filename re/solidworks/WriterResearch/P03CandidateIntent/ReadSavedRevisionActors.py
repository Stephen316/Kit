"""Read the observed standalone ModelHeader history with indexed revision actors."""

from dataclasses import dataclass

from HeaderLogs import KDefaultIds, KHeaderCounts
from convert.adapters.solidworks.Archive.Header.ReadHeadItems import ReadHeadItems
from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch


@dataclass(frozen=True)
class RevisionEvent:
    Kind: int
    Time: int
    UserSlot: int
    CompanySlot: int
    Span: tuple[int, int]


@dataclass(frozen=True)
class OwnedRevisionLog:
    TreeId: int
    Name: str
    Events: tuple[RevisionEvent, ...]


@dataclass(frozen=True)
class ModelSaveHistory:
    Users: tuple[str, ...]
    Companies: tuple[str, ...]
    Revisions: tuple[OwnedRevisionLog, ...]
    Creation: int
    Modified: int
    SessionStamp: int
    NextTreeId: int
    RevisionEnd: int

    def ModifierSlot(self, name):
        RequireArch(name in self.Users, True, "core modifier has a saved user owner")
        return self.Users.index(name)


def read_owner(fields, name, class_name, version):
    value = ArchiveNode.RequireNode(fields[name])
    RequireArch(value.ClassValue, RuntimeClass(class_name, version), "history owner")
    return value


def read_event(node, ordinal, user_count):
    fields = node.FieldsValue
    action, user, company = (fields[name] for name in ("f08", "f0c", "f10"))
    RequireArch(node.ClassValue, RuntimeClass("moStamp_c", 1), "history stamp class")
    RequireArch(
        (action, fields["operation"]),
        (int(ordinal > 0), "Modified" if ordinal else "Created"),
        "history stamp event",
    )
    RequireArch(
        0 <= user < user_count and company == 0, True, "history stamp table slots"
    )
    start, stop = node.StartOffset, node.EndOffset
    RequireArch(
        start is not None and stop is not None and start < stop,
        True,
        "history stamp source span",
    )
    return RevisionEvent(action, fields["f18"], user, company, (start, stop))


def read_revision(node, user_count):
    RequireArch(
        node.ClassValue, RuntimeClass("moLogs_c", 1), "feature history log class"
    )
    stamps = ReadHeadItems(node)
    RequireArch(1 <= len(stamps) <= 5, True, "feature history stamp count")
    return OwnedRevisionLog(
        node.FieldsValue["id"],
        node.FieldsValue["name"],
        tuple(read_event(stamp, i, user_count) for i, stamp in enumerate(stamps)),
    )


def ReadModelSaveHistory(header, generation):
    fields = ReadHeaderGraph(header, generation).FieldsValue
    users = read_owner(fields, "f10", "su_CStringArray", 0).FieldsValue["items"]
    companies = read_owner(fields, "f18", "su_CStringArray", 0).FieldsValue["items"]
    RequireArch(
        1 <= len(users) <= 2
        and len(set(users)) == len(users)
        and all(user and not any(char in user for char in "\0\r\n") for user in users),
        True,
        "observed distinct one-or-two-user ModelHeader roster",
    )
    RequireArch(companies, ("",), "observed blank ModelHeader company roster")
    logs = ReadHeadItems(read_owner(fields, "f20", "suObList", 1))
    RequireArch(len(logs) in KHeaderCounts, True, "ModelHeader feature history count")
    revisions = tuple(read_revision(node, len(users)) for node in logs)
    ids = tuple(log.TreeId for log in revisions)
    RequireArch(
        ids[: len(KDefaultIds)], KDefaultIds, "ModelHeader built-in log ownership"
    )
    RequireArch(
        len(set(ids)) == len(ids)
        and all(0 <= value < fields["f08"] for value in ids)
        and fields["f50"] == revisions[0].Events[0].Time,
        True,
        "history tree IDs and root clock",
    )
    owner = read_owner(fields, "f38", "moExtObject_c", 1)
    RequireArch(
        owner.StartOffset is not None, True, "ModelHeader self-reference boundary"
    )
    self_ref = owner.FieldsValue
    created = fields["f70"]
    modified = self_ref["f60"]
    RequireArch(
        self_ref["shared"]["f28"], created, "self file and ModelHeader creation clock"
    )
    RequireArch(created <= modified, True, "ModelHeader save chronology")
    return ModelSaveHistory(
        users,
        companies,
        revisions,
        created,
        modified,
        fields["f40"],
        fields["f08"],
        owner.StartOffset,
    )
