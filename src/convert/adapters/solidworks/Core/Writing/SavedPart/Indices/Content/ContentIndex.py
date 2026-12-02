from dataclasses import dataclass as DataClass


# the compatibility index owns the material labels and unit triple for one configured body
@DataClass(frozen=True, slots=True)
class ContentIndex:
    MaterialName: str
    MaterialId: str
    Units: tuple[int, int, int]
    AtomId: int
    BodyName: str
    Visible: bool
