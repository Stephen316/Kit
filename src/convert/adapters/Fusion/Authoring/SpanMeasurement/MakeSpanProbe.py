from dataclasses import replace as ReplaceData
from typing import Literal

from convert.adapters.Fusion.Authoring.SpanMeasurement.CompleteSpan import CompleteSpan
from convert.adapters.Fusion.Authoring.SpanMeasurement.SpanMeasEdit import SpanMeasEdit
from interchange.document.Models.DocumentModel import CadDocument


# each edited state starts from the same baseline so one probe cannot inherit another edit
def MakeSpanProbe(
    Model: CadDocument,
    RoleName: Literal["d1", "d3"],
    Expression: str,
    Amount: float,
    AlongMm: float,
    AgainstMm: float,
) -> SpanMeasEdit:
    Index = 0 if RoleName == "d1" else 2
    Driver = Model.parameters[Index]
    Previous = Driver.expression
    if Previous is None or Amount == Driver.value.value:
        raise ValueError(
            f"Fusion span measurement requires a distinct {RoleName} driving edit"
        )
    Other = AgainstMm if RoleName == "d1" else AlongMm
    if Amount == Other:
        raise ValueError(
            f"Fusion span measurement {RoleName} edit collapses independent distances"
        )
    Parameters = list(Model.parameters)
    Parameters[Index] = ReplaceData(
        Driver,
        value=ReplaceData(Driver.value, value=Amount),
        expression=ReplaceData(Previous, source=Expression),
    )
    Edited = ReplaceData(Model, parameters=tuple(Parameters))
    if RoleName == "d1":
        AlongMm = Amount
    else:
        AgainstMm = Amount
    return SpanMeasEdit(RoleName, CompleteSpan(Edited, AlongMm, AgainstMm))
