# Through-all hole research models

`WorkingHoleModel.Attach` and the pinned model subprocess now permit a missing or held blind-depth qualification when independent termination qualification is available. The binder still replays the qualified termination proof, checks exact owner, source and build, and requires the source-bound diameter profile. A proven through-all hole marks blind depth inapplicable. If the qualified termination is blind and no depth proof is supplied, depth remains held. A supplied validated depth proof is still replayed and must match the termination scope.

Offline verification used real working-hole typed geometry with constructed evidence to check through-all depth inapplicability and blind-depth holds, and exercised the termination-only isolated entrypoint with an inactive owner. No native capture or positive qualified replay was available for this change.
