from dataclasses import dataclass as MakeDataClass


# the generated operations and sketch identity must agree across both body stores
@MakeDataClass(frozen=True, slots=True)
class SpanTags:
    SketchId: int
    Operations: tuple[int, int]
    SideLabel: str
