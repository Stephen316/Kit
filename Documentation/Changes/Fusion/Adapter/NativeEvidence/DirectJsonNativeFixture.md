# Direct JSON inspection uses pinned native input

Queue candidate `adba5f99998b0d500bf5a8ab2abd4328629adf7c` failed native compatibility in `TestDirectJson`. Its fixture setup requested strict Fusion publication without a native measurement receipt. The measured-publication gate correctly refused that request before JSON serialization began.

The integration case now verifies that strict refusal preserves an occupied destination. It then reads the committed reconstruction archive and checks direct JSON writing through public readback equality. The source archive is pinned to SHA-256 `bb662739916ed12c21680f9e4b53f553625ea799f066ba4e7d2f88417ea55112`. The source and occupied destination must remain unchanged after inspection.

No production writer, measurement requirement, receipt or native acceptance rule changes. The retained archive remains unqualified for strict publication. JSON inspection does not establish vendor loadability or application usability.

All 14 selected real SDK integration cases passed in 11.56 seconds. They include both direct JSON cases and the existing material, mass, driver, control identity, receipt and stream refusal controls. Current-head remote checks, approval and native merge-group acceptance remain required.

See the [strict fixture setup gotcha](../../../../Gotchas/Conversion/Fusion/Fixtures/StrictWriterFixtureSetup.md).

The later integration of accepted CI rollout PR #448 at `c76180535669afa6000769245aff6b9001e8be2f` preserves its workflow, scheduling and regression gates. Only generated planning outputs needed conflict resolution. The fixture and production source remain unchanged from `b91733832204cf988a8857de14a415117bd3c368`. Fresh hosted checks, review and native queue acceptance remain required.
