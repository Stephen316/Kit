# Source-bound hole research model

`HoleResearchModel.Build(depth_profile, depth_prepared, termination_profile, termination_prepared, sources, working_reader, targets)` independently replays the qualified termination projection, a qualified depth projection when available, and the training-only circle profile learner. Targets are keyed by source SHA-256 and provide `path`, the exact typed `owner`, and optional `owner_evidence`. Diameter projection runs in the pinned working reader after source-build attestation. Fields combine only when source, build and owner agree, and retain their distinct provenance and proof pins.

The returned research model exposes editable parameter values for diameter and termination, and for depth only when a qualified blind depth is available. A through-all end marks blind depth inapplicable; missing blind depth is held. Diameter remains training-only, support remains unverified, and modifying this research object does not establish a native writer, vendor loadability or acceptance.

Offline verification used typed geometry from the real working hole with constructed receipts to exercise owner mismatch, held depth and through-all handling. No qualified depth or termination proof was available for a positive end-to-end replay, and no native capture or writeback was performed.
