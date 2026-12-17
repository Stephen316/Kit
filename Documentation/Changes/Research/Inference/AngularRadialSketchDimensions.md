# Angular and radial sketch dimension catalogue

The standalone SOLIDWORKS sketch catalogue compiles the written `dim-angular` and `dim-radius` recipes. Angular drivers use degrees at the recipe boundary and radians in the native API; the supported angle is bounded to 1–179 degrees. Radius drivers use millimetres. Each written driver has a distinct edit and analytic geometry expectation.

The capture reader records display dimension type and annotation attachment identities. The geometry gate requires angular and radial types, driving state, matching dimension value and attachment to the expected native sketch segments. Baseline, edited, restored and separately reopened measurements continue through the existing capture gates.

The complete configured C# capture source compiled against the installed interop assembly without launching SOLIDWORKS. Offline recipe compilation checked both baselines and their 35-to-50-degree and 12-to-18-millimetre edits, and rejected an unsupported angle. Native dimension creation, attachment identity, solver behavior and reopen measurements remain unverified; mismatches hold capture.

The written arc-length, ordinate, driven, tolerance and linked dimension recipes remain unimplemented pending evidence for their respective native dimension controls and readback. This change does not claim their coverage or native acceptance.
