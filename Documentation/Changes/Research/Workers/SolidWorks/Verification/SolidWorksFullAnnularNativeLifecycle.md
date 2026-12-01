# Measure the independently authored SOLIDWORKS full annular lifecycle

The isolated 360° holdout authored a fully constrained annular
profile with inner radius 3.25 mm, outer radius 8.75 mm and
height 16.5 mm. A fresh SOLIDWORKS 34.4.1.1011 process measured
the baseline at 3421.194399759285 mm³, then exercised the four
owned drivers and reopened each saved edit. The stock controls
matched before authoring and after reopening.

Two more owned processes verified the after-restoration archive.
The first repeated each driver edit against its native owner,
restored the original geometry after each change and saved the
final restored model. The next process reopened that exact archive
with zero load diagnostics and remeasured it before and after
rebuild. The native source lifecycle is complete for this case.

The standalone result applies to this vendor-authored source.
The catalogue retained deterministic reader diagnostics and
reported incomplete portable coverage. The separate 135° case
and the Kit writer still require their own evidence.

[Controller, four native processes and exact archive evidence](../../../../../../re/solidworks/measurements/2026/AnnularFullAngleNativeLifecycle.json) ·
[Separate mixed legacy authoring refusal](SolidWorksAnnularCatalogueAuthoringRefusal.md)
