# Guarded held-cohort recovery inspection

`GuardHeldRecovery.Check` inspects an original held batch against pinned supervisor state, transition request, recomputed completed-overlap evidence, original job and host pins, and a read-only cumulative allowance ledger. It reports alias collisions, missing exact case evidence, active owner controls and remaining budget. An owner-state binding must name the exact allowance policy, persistent directory and guard digest; an independently created replacement policy cannot satisfy that binding.

The current supervisor has no verified held-cohort admission entry. This inspection therefore always holds and does not precharge, change state or authorize capture. Native process custody and memory admission remain live supervisor responsibilities. A future transition requires an explicit owner-supported guard contract rather than treating this inspection as a release.

A fresh process used a Run37 batch, the corrected overlap receipt and a scratch 62-case test allowance. It detected a verified cut alias in the original 12-case batch, missing evidence mappings, the active cohort hold and absent owner allowance binding. The scratch ledger remained at zero charges. No native calls or shared-state changes occurred.
