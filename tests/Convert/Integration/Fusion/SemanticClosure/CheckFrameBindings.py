from math import isclose as IsClose
from typing import cast as CastValue

from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.FeatureDistExt import DistanceExtrude
from tests.Convert.Integration.Fusion.Offsets.OffsetCase import OffsetCase


# five native driver roles must remain independently bound to their measured values after json reload
def CheckDrivers(Document: CadDocument, Sample: OffsetCase) -> None:
    Feature = Document.feature_timeline[-1]
    Definition = Feature.definition
    assert isinstance(Definition, DistanceExtrude)
    Identities = {
        "AlongDistance": Definition.AlongParameterId,
        "AgainstDistance": Definition.AgainstParameterId,
        "ProfileOffset": Definition.StartOffsetId,
        "TaperAngle": Definition.TaperParameterId,
        "Side2TaperAngle": Definition.SecondTaperId,
    }
    Parameters = {Value.id: Value for Value in Document.parameters}
    assert len(Parameters) == 5 and set(Feature.parameter_ids) == set(Parameters)
    assert set(Identities.values()) == set(Parameters)
    Observations = CastValue(list[dict[str, object]], Sample.Reading["parameters"])
    for Measured in Observations:
        Identity = Identities[CastValue(str, Measured["role"])]
        assert Identity is not None
        Parameter = Parameters[Identity]
        assert Parameter.name == Measured["name"]
        assert Parameter.owner_id == Feature.id
        assert Parameter.attributes["native_name"] == Measured["role"]
        assert isinstance(Parameter.value.value, (int, float))
        Scale = 10.0 if Measured["unit"] == "mm" else 1.0
        assert IsClose(
            Parameter.value.value,
            CastValue(float, Measured["value"]) * Scale,
            abs_tol=1e-9,
        )
