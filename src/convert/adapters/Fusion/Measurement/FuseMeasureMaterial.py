from math import isclose as IsClose

from convert.adapters.Fusion.Measurement.ReadFuseMeas import (
    ReadMeasList,
    ReadMeasMap,
    ReadMeasNum,
)
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec


# a material measurement must link native density and mass to the measured solid volume
def ReadFuseMat(State: dict[str, object]) -> tuple[str, float, float]:
    (BodyValue,) = ReadMeasList(State.get("bodies"))
    BodyFields = ReadMeasMap(BodyValue)
    NameValue = BodyFields.get("material")
    if not isinstance(NameValue, str) or not NameValue.strip():
        raise ValueError("Fusion measurement lacks the native body material")
    Density = ReadMeasNum(BodyFields.get("density_kg_per_cm3"))
    MassValue = ReadMeasNum(BodyFields.get("mass_kg"))
    Volume = ReadMeasNum(BodyFields.get("volume_mm3"))
    if min(Density, MassValue, Volume) <= 0.0 or not IsClose(
        MassValue, Density * Volume / 1000.0, rel_tol=1e-8, abs_tol=1e-12
    ):
        raise ValueError(
            "Fusion measurement lacks consistent material mass and density"
        )
    return NameValue, Density, MassValue


# controls and native stages must report the same material and independently measured density
def IsFuseMat(First: dict[str, object], Second: dict[str, object]) -> bool:
    NameValue, Density, _ = ReadFuseMat(First)
    OtherName, OtherDensity, _ = ReadFuseMat(Second)
    return NameValue == OtherName and IsClose(
        Density, OtherDensity, rel_tol=1e-8, abs_tol=1e-12
    )


# measured material and mass must follow the typed authored density through arithmetic height changes
def CheckFuseMat(
    State: dict[str, object], SpecValue: DocumentSpec, HeightMm: float
) -> None:
    NameValue, Density, MassValue = ReadFuseMat(State)
    Expected = SpecValue.Material.Density
    Volume = SpecValue.WidthMm * SpecValue.DepthMm * HeightMm
    if (
        NameValue != SpecValue.Material.NameValue
        or not IsClose(Density, Expected / 1e6, rel_tol=1e-8, abs_tol=1e-12)
        or not IsClose(MassValue, Expected * Volume / 1e9, rel_tol=1e-8, abs_tol=1e-12)
    ):
        raise ValueError(
            "Fusion measurement disagrees with the emitted cuboid material"
        )
