from dataclasses import dataclass as MakeDataClass
from typing import Literal

from interchange.document.Models.DocumentModel import CadDocument


# independent expectations keep a native probe attached to its intended driver
@MakeDataClass(frozen=True, slots=True)
class SpanMeasEdit:
    Role: Literal["d1", "d3"]
    Expected: CadDocument
