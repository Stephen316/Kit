# SOLIDWORKS body mass uses the supplied density

The saved blind-boss native receipts use `IBody2.GetMassProperties(1.0)` to
measure solid geometry. Their `mass_kg` field contains the body mass evaluated
at 1 kg/m³. For a solid, SOLIDWORKS multiplies volume by the supplied density,
so the numerical value equals `volume_m3` in these receipts.

The observer reads document and effective density separately. Use the explicit
unit-density interpretation when comparing these receipts. An actual
material-mass measurement needs the material-aware model API. Preserve the
original raw receipt fields so their hashes still identify the observations.

[Production API reference](https://help.solidworks.com/2026/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IBody2~GetMassProperties.html)
