from typing import TYPE_CHECKING

from convert.LazyExport import KExportTable
from convert.LazyExport import ListExports
from convert.LazyExport import LoadExportMut

if TYPE_CHECKING:
    from convert.adapters.Fusion.Adapter import FusionReader
    from convert.adapters.Fusion.Authoring.MakeFusionDoc import MakeFusionDoc
    from convert.adapters.Fusion.Authoring.PrepareNeutral import PrepareNeutral
    from convert.adapters.Fusion.Authoring.PublishSpan import PublishSpan
    from convert.adapters.Fusion.Authoring.SpanCandidate import SpanCandidate
    from convert.adapters.Fusion.Bridge.ReencodeCuboid import ReencodeCuboid
    from convert.adapters.Fusion.Writer import FusionWriter

# the supported export surface must stay explicit so native adapter translation does not expose incidental implementation imports
__all__ = (
    "FusionReader",
    "FusionWriter",
    "MakeFusionDoc",
    "PrepareNeutral",
    "PublishSpan",
    "ReencodeCuboid",
    "SpanCandidate",
)

# deferred exports keep archive readers from loading the authoring and writer stacks on import
KPublicExports: KExportTable = {
    "FusionReader": ("convert.adapters.Fusion.Adapter", "FusionReader"),
    "FusionWriter": ("convert.adapters.Fusion.Writer", "FusionWriter"),
    "PrepareNeutral": (
        "convert.adapters.Fusion.Authoring.PrepareNeutral",
        "PrepareNeutral",
    ),
    "ReencodeCuboid": (
        "convert.adapters.Fusion.Bridge.ReencodeCuboid",
        "ReencodeCuboid",
    ),
    "PublishSpan": (
        "convert.adapters.Fusion.Authoring.PublishSpan",
        "PublishSpan",
    ),
    "SpanCandidate": (
        "convert.adapters.Fusion.Authoring.SpanCandidate",
        "SpanCandidate",
    ),
    "MakeFusionDoc": (
        "convert.adapters.Fusion.Authoring.MakeFusionDoc",
        "MakeFusionDoc",
    ),
}


# module attribute fallback resolves each public adapter name only when a caller first uses it
def __getattr__(NameText: str) -> object:
    return LoadExportMut(__name__, globals(), KPublicExports, NameText)


# interactive discovery still lists deferred adapter names before their first use
def __dir__() -> list[str]:
    return ListExports(globals(), KPublicExports)
