from dataclasses import asdict as AsDict
import json as JsonCodec
from pathlib import Path as FilePath

from convert.adapters.solidworks.Core.Native import DecodeNative
from convert.adapters.solidworks.Core.ParseDisplay import ParseDisplay
from tests.Convert.Solidworks.Core.MoveMetric.MetricCaseData import MetricCaseData


# independent process decoding exercises binary framing ownership metadata and projection together
def RunMetricCases() -> None:
    Modes = JsonCodec.loads(FilePath("Modes.json").read_bytes())
    Reports: dict[str, object] = {}
    for ModeName in Modes:
        Keywords, Resolved, Metadata = MetricCaseData(ModeName)
        Display = ParseDisplay(Metadata)
        Model = DecodeNative(Keywords, Resolved, Display=Display)
        Feature = next(Feature for Feature in Model.features if Feature.object_id == 20)
        Reports[ModeName] = {
            "dimensions": [AsDict(Dimension) for Dimension in Feature.dimensions],
            "scalars": [AsDict(Scalar) for Scalar in Model.scalars],
            "display": None if Display is None else AsDict(Display),
        }
    print(JsonCodec.dumps(Reports, allow_nan=False))


if __name__ == "__main__":
    RunMetricCases()
