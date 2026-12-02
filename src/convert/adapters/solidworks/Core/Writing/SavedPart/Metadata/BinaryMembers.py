from struct import pack as PackValue

from convert.adapters.solidworks.Container.Archive import EncodeNull
from convert.adapters.solidworks.Container.Bookkeeping import EncodePartMeta, PartStamps
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Container.Definition import ArchiveWriter
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink

# the member owns native custom properties independently of the visible xml views
KPropertyManager = "Contents/CusProps"

# embedding and accompanying image presentation have separate native counts
KOleMembers = ("Contents/OleItems", "OleItemInformation/OLE_Item_Data")

# the licensed package scalar is stored under the ordinary emodel metadata owner
KPackageLicense = "Contents/eModelLic"


# both supported empty property owner inventories allocate objects using shared archive grammar
def EmitEmptyProps(HasCutList: bool) -> bytes:
    Writer = ArchiveWriter()
    Writer.BeginObject("moCusPropMgr_c", 1)
    for Scalar in (-1, 1, 1, 0):
        Writer.i32(Scalar)
    Writer.BeginObject("moCusPropContainer_c", 1)
    Writer.BeginObject("moFilePropContainer_c", 1)
    Writer.raw(EncodeNull())
    Writer.raw(EncodeNull())
    if HasCutList:
        Writer.BeginObject("moCutListPropContainer_c", 1)
        Writer.i32(0)
        Writer.i32(0)
    else:
        Writer.raw(EncodeNull())
    Writer.raw(EncodeNull())
    Writer.i32(0)
    Writer.u8(0)
    return Writer.build()


# source recognition selects a typed empty container shape and emits its generated representation
def BuildEmptyProps(BufferValue: bytes) -> bytes:
    for HasCutList in (True, False):
        Generated = EmitEmptyProps(HasCutList)
        if BufferValue == Generated:
            return Generated
    raise ValueError("the saved part has an unsupported populated property owner")


# native archive state supplies current update counters with no extra embedded owners
def BuildPartBinary(Archive: SldprtArchive, LinkValue: NativeLink) -> dict[str, bytes]:
    FieldsValue = LinkValue.ConfigValue.HeaderValue.FieldsValue
    Creation, Update, BodyStamp, License = (
        FieldsValue[MemberName] for MemberName in ("f70", "f40", "f44", "f7c")
    )
    if (
        type(Creation) is not int
        or type(Update) is not int
        or type(BodyStamp) is not int
        or type(License) is not int
        or License != 4
    ):
        raise ValueError("the saved part has unsupported bookkeeping")
    Members = {Member: PackValue("<I", 0) for Member in KOleMembers}
    Members.update(EncodePartMeta(19000, PartStamps(Creation, Update, BodyStamp)))
    Members[KPropertyManager] = BuildEmptyProps(Archive.require(KPropertyManager))
    return Members
