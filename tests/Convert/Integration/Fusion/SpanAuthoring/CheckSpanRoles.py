from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.FeatureDistExt import DistanceExtrude


# the reopened values must remain separate literals owned by their resulting extrusion
def CheckSpanRoles(Original: CadDocument, Reopened: CadDocument) -> None:
    Feature = Reopened.feature_timeline[-1]
    Definition = Feature.definition
    assert isinstance(Definition, DistanceExtrude)
    assert Definition.SideMode == "two_sided" and Definition.StartOffsetId is None
    Identities = (
        Definition.AlongParameterId,
        Definition.TaperParameterId,
        Definition.AgainstParameterId,
        Definition.SecondTaperId,
    )
    assert len(set(Identities)) == 4 and Feature.parameter_ids == Identities
    assert len(Reopened.parameters) == len(Original.parameters) == 4
    for Requested, Actual, RoleText in zip(
        Original.parameters,
        Reopened.parameters,
        ("AlongDistance", "TaperAngle", "AgainstDistance", "Side2TaperAngle"),
        strict=True,
    ):
        assert Actual.owner_id == Feature.id and Actual.name == Requested.name
        assert Actual.attributes["native_name"] == RoleText
        assert Actual.value == Requested.value
        assert Actual.expression is not None and Requested.expression is not None
        assert Actual.expression.source == Requested.expression.source
        assert not Actual.expression.parameter_ids
