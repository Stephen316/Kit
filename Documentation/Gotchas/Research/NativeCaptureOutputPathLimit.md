# Native capture output path limit

An otherwise valid registered case can fail before SOLIDWORKS starts when the full output path plus the recipe, case and edit suffix reaches the application's 260 UTF-16-unit limit. Python long-path support does not remove this application boundary.

Preflight every configured case through the existing `CheckBatchPaths` with the actual planned native-attempt prefix. Choose a short physical output directory before dispatch. Preserve a rejected attempt and its exact path-limit diagnostic; only an explicit shorter-path remediation permits another attempt of those still-unverified cases. Do not relax the application limit or repeat a completed native control.

The live forward-depth/geometry/profile controls exposed this boundary before any native case verified. Their shorter physical output admission retains the rejected programme, case-input digest and preflight receipt locally.
