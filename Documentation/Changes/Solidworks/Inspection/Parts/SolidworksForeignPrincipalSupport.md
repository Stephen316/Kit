# SOLIDWORKS foreign principal support fallback

The public reader keeps a principal sketch attachment unqualified when the
modern reference's local owner fails validation, even if the remaining
coordinates match a known datum. The compatibility reader still provides a
plane for inspection. Its support source remains `stream-order`, without a
typed support-reference span.

The typed rectangle reader already follows the actual principal datum in the
native P03 sources. It records `typed-archive-reference` and the four-byte
feature selector at offset 11577 in `Contents/Config-0-ResolvedFeatures`.
The original front and independent right-plane files bind different datum
owners. The reversed front extrusion keeps that same Front Plane attachment
and its separate negative extrusion direction. Both SDK modes and the CLI
exercise these distinctions.

Repacked variants of the original Front Plane source substitute a
configuration name object for the part owner, select an absent object,
set the external-unit flag, select an absent datum or contradict the saved
axis. Each changes one field of the resolved member. The first four lose
qualification and retain inspection on a framed plane. The contradictory axis
belongs to the actual local owner and still raises a format error in both
public modes.

[Native P03 placement and loader evidence][p03-evidence] · [fallback ownership
gotcha][fallback]

[p03-evidence]: ../../../Research/Readers/SolidWorksRectangularPlaneEvidence.md
[fallback]: ../../../../Gotchas/Conversion/Solidworks/Readers/ForeignPrincipalFallback.md
