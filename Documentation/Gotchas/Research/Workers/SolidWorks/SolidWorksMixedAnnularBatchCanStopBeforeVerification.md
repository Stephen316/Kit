# SOLIDWORKS mixed annular batch can stop before verification

The pinned P05 legacy catalogue generated a 360° baseline on
each of three owned attempts. The 135° case then failed in the
initial builder with a geometry selection exception. The stack
stopped at the builder and did not identify which selector failed.
The failed batch left both cases without controller-accepted
native evidence, even though the full-ring baseline files existed.

Retain the managed attempt receipts and the unaccepted files
under their original pins. To progress an unaffected case, prepare
and run a separately sealed single-case intake. Its eventual
results apply to that case.

[Measured native refusal and baseline archive hashes](../../../../Changes/Research/Workers/SolidWorks/Verification/SolidWorksAnnularCatalogueAuthoringRefusal.md)

A separate observation-only run found the missing inner baseline corner:
the rectangle returned both inner points at world X = 0 before explicit
constraints. The expected inner coordinate was 1.75 mm. The outer radius
and height still matched. The mechanism behind the substitution remains
unproven. A separate disposable authoring experiment can measure whether
[ISketchManager.AddToDB](https://help.solidworks.com/2024/english/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.isketchmanager~addtodb.html)
preserves the intended corners. Record the initial setting and restore it
after the creation call. [Exact diagnostic](../../../../Changes/Research/Workers/SolidWorks/Verification/SolidWorksAnnularInnerCornerDiagnostic.md)

The later AddToDB probe restored the expected 1.75 mm inner edge
before explicit constraints and restored the previous setting.
The native process separately failed during COM cleanup. The probe
did not produce a dimensioned or saved 135° case.
[Measured setting and process receipts](../../../../Changes/Research/Workers/SolidWorks/Verification/SolidWorksAnnularAddToDbNativeObservation.md)
