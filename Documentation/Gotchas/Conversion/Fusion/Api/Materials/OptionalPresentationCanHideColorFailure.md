# Optional presentation can hide color readback failure

Expected: every passing native generation observation proves the requested effective RGBA.

Observed: color readback shared an optional presentation exception handler.
If the API raised `AttributeError` or `RuntimeError` before producing the tuple, the stage skipped its conditional color comparison and could pass.

Read and validate effective RGBA outside the optional presentation handler.
Keep broader presentation errors separate, and retain a failed stage receipt when color cannot be measured.
Historical receipt status alone does not establish that its color was observed.

Evidence: [blocking review](https://github.com/TryUniCAD/Kit/pull/307#discussion_r4734114732).
