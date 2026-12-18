# Ellipse and parabola sketch catalogue

The standalone SOLIDWORKS sketch catalogue compiles the written full ellipse, partial ellipse and parabola recipes. The full ellipse binds strictly ordered major and minor radius controls and recompiles independent edits for both. The fixed partial ellipse and parabola retain their written geometry. Reopen comparisons inspect ellipse centre and axis points, parabola apex and focus, endpoints where applicable, analytic curve length, area, native ownership and constraint state. Ellipse lengths use numerical quadrature independent of the native length measurement.

The configured capture C# sources compiled against the installed interop assembly without launching SOLIDWORKS. Offline recipe compilation produced all three geometries, the two full-ellipse edits, and rejected equal or reversed axes. Changed ellipse axis and parabola focus points were rejected. Native creation, constraints, edits and independent reopened measurements remain unverified and must pass the existing capture gates. No native acceptance is claimed.

The written rho-based conic remains unavailable: its stored rho cannot yet be measured through the documented construction contract. See [the conic rho gotcha](../../../../Gotchas/Research/Recipes/Capture/ConicRhoCaptureBinding.md).
