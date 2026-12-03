from collections.abc import Mapping

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.LifetimeRequests import (
    StageRequests,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.ReadObservation import (
    ReadObservation,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    RequireProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.StageData import (
    StageData,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# compare native kernel values only across the independent occurrences of exactly the same state
def CheckLiveStates(
    Lifetimes: Mapping[str, StageData],
    Requests: tuple[SpanRequest, SpanRequest, SpanRequest],
) -> None:
    MetricStates: dict[str, tuple[str, ...]] = {}
    AssetFacts: str | None = None
    for NameValue, Stage in Lifetimes.items():
        State, Edited = StageRequests(NameValue, Requests)
        for Phase, Observation in Stage.Observations.items():
            Current = Edited if Phase == "edited" and Edited is not None else State
            try:
                Metrics, Finish = ReadObservation(Observation, Current)
                StateKey = Current.AlongExpression + "|" + Current.AgainstExpression
                RequireProof(
                    MetricStates.setdefault(StateKey, Metrics) == Metrics,
                    "exact native solver metric parity",
                )
                RequireProof(
                    AssetFacts is None or AssetFacts == Finish,
                    "exact native material and finish property parity",
                )
                AssetFacts = Finish
            except ValueError as Error:
                raise ValueError(f"{NameValue} {Phase}: {Error}") from Error
