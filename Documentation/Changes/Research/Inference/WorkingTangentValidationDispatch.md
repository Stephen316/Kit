# Dispatch independent tangent holdouts through the capture owner

Call `WorkingTangentValidationDispatch.Attach(learning, tangent_comparison,
run, save, digest_file, dispatch=False)` after the tangent comparison.
Capture requires both `dispatch=True` and
`learning.tangent_validation_owner.automatic=true`. The owner specifies
`config`, `sha256`, `directory`, and `capture_budget=3`. Its configuration
and digest match the working radius guard. The guard must name the same
existing absolute `tangent_validation_owner_directory` and a
`tangent_validation_capture_budget` of three. Its directory starts empty.
Radius, discovery and adjacent-chain fixture allowances keep their own scopes.

The tangent and offset qualification paths share one attempt ledger
protocol. The tangent adapter pins the sealed discovery and validation plan,
then checks the guard, current exposure, native claims and radius reservation
before each charge. The existing `ProgressCapture` process checks the
pinned configuration and holds the native lock for every authorized capture.

A later working run can replay the frozen discovery with no new comparison.
An interrupted slot stays charged. A sealed slot advances only after its
exact request, normalized case, charged directory and report replay agree.
The three verified reports feed the saved-switch qualification as soon as
they are available. Publication, registry admission and native conversion
acceptance remain unestablished. The adjacent-chain fixture still covers
propagation geometry.

Offline verification kept the deployed guard unchanged. The owner stop,
zero allowance, missing opt-in, forged discovery, changed exposure and a
changed radius reservation all refused before a charge. A scratch harness
supplied three previously compiled requests at the qualification boundary.
The real capture subprocess refused a changed configuration pin before
native authoring. One charge survived an interrupted run and a later run
without a comparison. An external claim without its validation role also
refused. The SOLIDWORKS process inventory was unchanged. Tangent evidence
SHA-256 was
`ba6dee9373075beb29e647fe7e9b1163088c8615c073387a7220ce1f5038af78`.
The shared offset path also passed its Run37, exposure, custody and restart
checks with evidence SHA-256
`95b1a0e3cbaf5f36c9e6f3abfe8fc2fad26eb732849ba06196aa43c267a152d2`.
Fresh tangent discovery and the three genuine holdout reports remain pending.
