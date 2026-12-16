# Tangent propagation readback

Use the [retained counterexample procedure](SwitchCounterexamples.md) to
produce a reviewed fillet Result.json. Keep its SHA-256 with that result.
Run the following commands in the authoring directory of the pinned checkout.

```sh
python -B SwitchReadback.py CONFIG RESULT SHA256 OUTPUT plan
python -B SwitchReadback.py CONFIG RESULT SHA256 OUTPUT capture
python -B SwitchReadback.py CONFIG RESULT SHA256 OUTPUT replay
python -B SwitchReadback.py project RECEIPT RECEIPT_SHA256 PART BUILD SDK_ROOT
```

CONFIG is the trusted experiment configuration beside the guard snapshot.
Use an absolute output directory. Plan checks historical coverage, the first
control, normalized case and current admission. Capture uses the shared native
owner for one independently ordered fillet variation. Replay requires the
existing admission and report and cannot launch a capture. Both compare
candidate predictions with fresh-process measurements. Keep the report,
archives and SwitchComparison.json together. Project uses the latter with
its digest and the same clean reader and runner. A revision change requires
replay. A held result must not be used as a rule.

On build 34.4.1, revision 91265aff5c captured four saves with propagation
disabled before the edit sequence. Seven of the eight candidates disagreed.
Revision 00a9ccb55a replayed the remaining projection across 70 discovery
and 15 reserved saves. All 15 single-bit negative controls inverted the
prediction. Project returned false on the new baseline and refused 34.4.2.
This remains scoped research for the measured feature records. No other
fillet type, assembly, full semantic read or production acceptance follows.
