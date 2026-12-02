from hashlib import sha256 as HashBytes

from pytest import raises as RaisesError

from convert.adapters.solidworks.Archive.Config.ReadPartConfig import ReadPartConfig
from convert.adapters.solidworks.Archive.Config.WriteConfigMut import WriteConfigMut
from convert.adapters.solidworks.Container.Container import SldprtArchive
from tests.Convert.Api.ApiTestPaths import KRootPath
from tests.Convert.Solidworks.Core.ConstrainedBossBrep.SourceOrderFixture import (
    SourceFixture,
)

# the two measured inputs allocate the same ghost body in different configuration locations
KSourcePart = (
    KRootPath
    / "re/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT"
)

# the source and candidate carry the same typed point reference and empty optional geometry
KGhostState = {
    "f80": 10001,
    "fe0": 2,
    "n": 1,
    "objects": [
        {
            "o": {
                "f08": 10001,
                "f0c": 20,
                "f10": 0,
                "fc0": -1,
                "nb0": 1,
                "fa0": [{"v": -1}],
                "has_f50": 0,
                "nf0": 0,
                "ff0": [],
            },
        },
    ],
}


# full configuration inspection must preserve the ghost owner without authorizing its writer
def TestGhostConfig() -> None:
    SourcePart = KSourcePart.read_bytes()
    Candidate, _ = SourceFixture()
    assert HashBytes(SourcePart).hexdigest() == (
        "db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357"
    )
    for FileData, Counter, StartOffset, ConfigDigest in (
        (
            SourcePart,
            111,
            3184,
            "49ee95a6c78af9c059f4040a3095257a8e3bf2d43d07141f4a2483c6b7c78460",
        ),
        (
            Candidate,
            109,
            3085,
            "59e756785a1b8253f616db40c8fdf88b9e35a722d25cbf6dc3d46bf73d88e7bd",
        ),
    ):
        Archive = SldprtArchive.from_bytes(FileData)
        Payload = Archive.require("Contents/Config-0")
        assert HashBytes(Payload).hexdigest() == ConfigDigest
        assert HashBytes(Payload[StartOffset : StartOffset + 32]).hexdigest() == (
            "652e17d92a22ae9f1fd471b19a48f19e210ae427ef7e08e7e1d7be5c694df176"
        )
        GraphValue = ReadPartConfig(Archive)
        assert GraphValue.RootValue.EndOffset == len(Payload)
        assert GraphValue.MapValue.CounterValue == Counter
        assert GraphValue.RootValue.FieldsValue["fd90"] == KGhostState
        with RaisesError(
            ValueError, match="unqualified populated SOLIDWORKS ghost rows"
        ):
            _ = WriteConfigMut(GraphValue.RootValue, 19000, GraphValue.HeaderValue)
