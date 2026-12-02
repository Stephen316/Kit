from re import sub as ReplaceText
from xml.etree.ElementTree import fromstring as ParseXml

from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Api.ApiTestPaths import KRootPath
from tests.Convert.Solidworks.Core.ConstrainedBossBrep.SourceOrderFixture import (
    ReadBossPart,
    SourceFixture,
)
from tests.Convert.Solidworks.Properties.RunPartText import KPartCorpus

# the vendor save and generated source order part have independent save clocks
KVendorPart = (
    KRootPath
    / "re/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT"
)

# a separate summary owner provides save history independently of literal text values
KSummaryMember = "docProps/core.xml"

# the bounded unsupported property path exposes only qualified save provenance
KSummaryProof = "solidworks.summary_save_provenance"

# the active native configuration owns the physically present empty property bag
KConfigMember = "docProps/Config-0-Properties.xml"

# empty configured scope is independently retained while broad text admission stays guarded
KConfigProof = "solidworks.empty_configuration_property_owner"


# both sdk modes preserve the independently parsed source clocks and save identity
def TestSaveSummary() -> None:
    Candidate, _ = SourceFixture()
    for FileData in (KVendorPart.read_bytes(), Candidate):
        Archive = SldprtArchive.from_bytes(FileData)
        PropsData = ParseXml(Archive.require(KSummaryMember))
        Expected = dict(
            zip(
                ("last_modified_by", "created_utc", "modified_utc"),
                (ChildValue.text for ChildValue in PropsData),
                strict=True,
            )
        )
        for IncludeBrep in (True, False):
            Document = ReadBossPart(FileData, IncludeBrep=IncludeBrep)
            assert Document.metadata[KSummaryProof] == Expected
            assert "document_summary" not in Document.metadata
            assert any(
                ItemValue.code == "solidworks.part_text_properties_unavailable"
                for ItemValue in Document.diagnostics
            )


# an invalid clock withholds the optional proof without changing inspected geometry
def TestBadClock() -> None:
    Candidate, _ = SourceFixture()
    Archive = SldprtArchive.from_bytes(Candidate)
    PropsData = ReplaceText(
        rb"(<dcterms:created>)[^<]+(</dcterms:created>)",
        rb"\g<1>2026-02-29T11:00:00Z\g<2>",
        Archive.require(KSummaryMember),
        count=1,
    )
    assert PropsData != Archive.require(KSummaryMember)
    Changed = BuildSldprt(
        {**Archive.streams, KSummaryMember: PropsData},
        Template=Candidate,
    )
    Reference = ReadBossPart(Candidate)
    Document = ReadBossPart(Changed)
    assert KSummaryProof not in Document.metadata
    assert Document.brep == Reference.brep and Document.bodies == Reference.bodies
    assert Document.diagnostics == Reference.diagnostics


# both read modes and public json preserve the actual empty configuration owner
def TestConfigOwner() -> None:
    Candidate, _ = SourceFixture()
    Cases = (
        *(
            PathValue.read_bytes()
            for PathValue in sorted(KVendorPart.parent.glob("*.SLDPRT"))
        ),
        Candidate,
    )
    assert len(Cases) == 9
    for FileData in Cases:
        for IncludeBrep in (True, False):
            Document = ReadBossPart(FileData, IncludeBrep=IncludeBrep)
            (ConfigValue,) = Document.configurations
            Expected = {
                "configuration_id": ConfigValue.id,
                "native_configuration_id": 0,
                "name": ConfigValue.name,
            }
            assert Document.metadata[KConfigProof] == Expected
            RoundTrip = CadDocument.from_json(Document.to_json())
            assert RoundTrip.metadata[KConfigProof] == Expected
            assert "custom_properties" not in ConfigValue.attributes
            assert any(
                Value.code == "solidworks.part_text_properties_unavailable"
                for Value in Document.diagnostics
            )


# missing invalid or misdirected sidecars cannot prove an empty configuration owner
def TestConfigProof() -> None:
    Candidate, _ = SourceFixture()
    Archive = SldprtArchive.from_bytes(Candidate)
    Members = dict(Archive.streams)
    Sidecar = Members.pop(KConfigMember)
    LiteralPart = SldprtArchive.from_bytes(
        (KPartCorpus / "part-properties/CircularProperties.SLDPRT").read_bytes()
    )
    NamedSidecar = LiteralPart.require(KConfigMember)
    assert NamedSidecar != Sidecar
    Reference = ReadBossPart(Candidate)
    for PropertyMembers in (
        {},
        {"docProps/Config-1-Properties.xml": Sidecar},
        {KConfigMember: b"<broken>"},
        {KConfigMember: NamedSidecar},
    ):
        Changed = BuildSldprt(
            {**Members, **PropertyMembers},
            FileId=Archive.file_id,
            FormatVersion=Archive.format_version,
        )
        Document = ReadBossPart(Changed)
        assert KConfigProof not in Document.metadata
        assert Document.diagnostics == Reference.diagnostics
        assert Document.brep == Reference.brep and Document.bodies == Reference.bodies
