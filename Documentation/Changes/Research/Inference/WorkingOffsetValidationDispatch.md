# Dispatch independent offset holdouts through the capture owner

`WorkingOffsetValidationDispatch.Attach(learning, offset_comparison, run,
save, digest_file, dispatch=False)` attaches the qualification receipt with
capture status. Dispatch requires both `dispatch=True` and
`learning.offset_validation_owner.automatic=true`. This owner declares
`config`, `sha256`, `directory`, and `capture_budget=3`. The configuration and
digest must match the working extrusion guard. The guard must name the same
existing absolute `offset_validation_owner_directory` and an
`offset_validation_capture_budget` of three. Its allowance directory starts
empty. The crossed-offset discovery capture keeps its separate allowance.

The owner freezes the successful discovery, working qualification scope and
three exact holdout requests. It rechecks current exposure, competing
reservations and guard admission before charging each slot. The existing
`ProgressCapture` process checks the pinned configuration and owns the
native lock. Run37 continues holding the offset scope while the guard records
that hold.

One charge precedes each capture. An interrupted or unsealed slot stays
charged and blocks further attempts. A later working run can replay the
original discovery and reservation even if its own proposal differs. Only
reports verified against the exact charged request and directory advance
the roster. Once all three reports seal, the qualification check consumes
their fresh native evidence. Registry admission, publication and native
conversion acceptance remain unestablished.

Offline verification kept the deployed guard and Run37 hold in force. It
refused zero allowance, missing opt-in, forged discovery, changed exposure,
and an external claim without the exact validation role. A scratch harness
supplied the prior offline planning result at the qualification boundary.
The real pinned capture subprocess then refused an intentionally changed
configuration pin before native authoring. One charge survived an interrupted
run and a later working run with no new comparison. SOLIDWORKS process inventory
was unchanged. Process evidence SHA-256 was
`8f2a28cc86a152f98ecd7f275fedd8057f8d5c2a9f904e63fd059f01b32bf134`.
Fresh crossed discovery and the three genuine holdout captures remain pending.
