from dataclasses import dataclass as DataClass
from decimal import Decimal


# saved keyword rows preserve persistent ids and the display decimal
@DataClass(frozen=True, slots=True)
class KeywordPlan:
    Profile: tuple[str, int]
    BossValue: tuple[str, int]
    Depth: tuple[str, int]
    Display: Decimal
