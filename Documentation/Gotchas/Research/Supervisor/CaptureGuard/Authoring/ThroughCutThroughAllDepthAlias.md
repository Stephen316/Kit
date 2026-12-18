# A through-all P04 control can alias another configured depth

The paired P04 builder saves a through-all variant even when the case
starts with a blind cut. The ordinary case hash includes the configured
blind depth. Two through-all variants can therefore have different hashes
with the same active native inputs.

Keep the full normalized case tokens. Also compare the through-all scope
without the inactive depth. Apply that comparison to proposed cases,
cohort plans, and existing claims before checking disjointness.
See the [automatic conditional cut replay](../../../../../Changes/Research/Supervisor/Catalogue/Integration/AutomaticConditionalCutControls.md).
