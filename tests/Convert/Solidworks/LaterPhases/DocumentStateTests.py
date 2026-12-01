from dataclasses import replace as ReplaceValue
from json import loads as LoadJson
from pathlib import Path as FilePath
from sys import version_info as KPythonVersion

from pytest import mark as TestMark

from tests.Convert.Commands.BuildInactive import BuildInactive
from tests.Convert.Commands.CliProcess import CliProcess
from tests.Convert.Solidworks.Properties.RunPartText import KPartCorpus


# the public decode envelope must keep identically named properties in their authored scopes
def TestScopeText(TmpPath: FilePath) -> None:
    Source = KPartCorpus / "part-properties/CircularProperties.SLDPRT"
    Result = CliProcess(
        TmpPath, "decode", str(Source), "--configuration", "modeled default"
    )
    assert Result.returncode == 0, Result.stderr
    Decoded = LoadJson(Result.stdout)
    assert Decoded["layer"] == "neutral" and Decoded["partial"] is False
    Document = Decoded["document"]
    (Configuration,) = Document["configurations"]["$tuple"]
    assert Configuration["name"] == "modeled default"
    assert Configuration["active"] is True
    assert Document["metadata"]["custom_properties"] == {
        "KitBatch": "Run B7 & B8",
        "KitMaterialNote": "Ring stock β",
        "KitRevision": 'fit "R2" <limit>',
    }
    assert Configuration["attributes"]["custom_properties"] == {
        "KitRevision": 'Configuration "Q4"',
        "KitSetting": "Diameter option",
    }


# a saved inactive neutral variant makes ignoring the cli selection flag observable
@TestMark.skipif(
    KPythonVersion < (3, 14), reason="qualified sdk geometry requires python 3.14"
)
def TestPickConfig(TmpPath: FilePath) -> None:
    Document = BuildInactive("Unordered")
    ActiveConfig = ReplaceValue(
        Document.configurations[0],
        name="Active",
        active=True,
        attributes={"choice": "base"},
    )
    OtherConfig = ReplaceValue(
        ActiveConfig,
        id="alternate",
        name="Alternate",
        active=False,
        attributes={"choice": "variant"},
    )
    Document = ReplaceValue(Document, configurations=(ActiveConfig, OtherConfig))
    Source = TmpPath / "configurations.json"
    Original = Document.to_json()
    _ = Source.write_text(Original, encoding="utf-8")
    Default = CliProcess(TmpPath, "decode", str(Source))
    Selected = CliProcess(
        TmpPath, "decode", str(Source), "--configuration", "Alternate"
    )
    assert Default.returncode == Selected.returncode == 0, (
        Default.stderr + Selected.stderr
    )
    Before = LoadJson(Default.stdout)["document"]["configurations"]["$tuple"]
    After = LoadJson(Selected.stdout)["document"]["configurations"]["$tuple"]
    assert [(Config["name"], Config["active"]) for Config in Before] == [
        ("Active", True),
        ("Alternate", False),
    ]
    assert [(Config["name"], Config["active"]) for Config in After] == [
        ("Active", False),
        ("Alternate", True),
    ]
    assert [Config["attributes"]["choice"] for Config in After] == ["base", "variant"]
    assert Source.read_text(encoding="utf-8") == Original
