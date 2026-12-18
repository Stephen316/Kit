# Referenced curve qualification

The SOLIDWORKS qualification catalogue accepts the written `curve-composite` and `curve-ref-points` baselines on the pinned block. The composite selects the three specified top edges, while the reference point curve selects the two specified vertices in order. Reopened readings retain the native source identities and trimmed curve geometry. The independent checker requires the correct source roster, open vertex curve, unchanged block mass and bounds, expected endpoints, path samples and analytic curve length.

Verification: five reference curve compiler cases passed against installed interop without launching SOLIDWORKS. Synthetic receipt process checks accepted both new controls and rejected altered source identities, measured geometry and length. Native creation, source selection, reopened controls and geometry remain unverified and mismatches fail qualification. These are research captures and do not establish production CAD acceptance.
