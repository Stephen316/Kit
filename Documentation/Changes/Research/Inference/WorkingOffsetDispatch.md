# Dispatch a crossed offset switch control through the capture owner

`WorkingOffsetDispatch.Attach(learning, offset_challenge, run, save,
digest_file, dispatch=False)` attaches the working offset comparison with a
dispatch receipt. A caller may opt in with `dispatch=True`. Launch also requires
`learning.offset_switch_owner.automatic` to be `true`, with `config`, `sha256`,
`directory`, and a `capture_budget` of one. The configuration and digest must
match the working extrusion guard. The guard must name the same existing
absolute `offset_switch_owner_directory` and an `offset_switch_capture_budget`
of one. The allowance directory starts empty. The crossed-revolve allowance
keeps its existing scope.

The adapter checks the current guard and exposure and freezes the one exact
request from the working comparison. It charges the normalized case before
launching the existing `ProgressCapture` process with the pinned configuration.
A Run37 feature hold, prior owner claim, competing reservation or missing
allowance can prevent dispatch. The existing native process lock still governs
capture. The current deployment leaves the allowance absent and Run37 holds
the offset scope.

The charge preserves the original proposal and stays spent after interruption.
Later working runs replay that proposal and can consume an independently
sealed report from the same charged directory. The native receipt verifier
reads the configured recipe, and the crossed-offset comparator checks the
native contrast and scores the frozen candidates. The comparison remains
discovery evidence. Publication and CAD acceptance stay unestablished.
