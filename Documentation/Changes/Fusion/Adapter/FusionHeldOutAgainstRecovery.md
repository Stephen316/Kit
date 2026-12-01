# Recover a held-out Fusion circular span measurement

The held-out source-bound circular span case passed its native lifecycle in
Fusion 2706.1.17 after operator recovery. Both native controls passed. Each
of the eight stages used a separate process, verified by job identity and
Windows creation time.

| Driving parameter | Baseline | Edited | Restored |
| --- | ---: | ---: | ---: |
| Along distance (mm) | 31 | 38.125 | 31 |
| Along probe volume (cm³) | 6.715547 | 7.812356 | 6.715547 |
| Against distance (mm) | 12.625 | 15.375 | 12.625 |
| Against probe volume (cm³) | 6.715547 | 7.138877 | 6.715547 |

Each edited and restored archive rebuilt in a fresh native process. The
pinned strict SDK read all four saves. The edited against-distance save
matched exactly. The other saves preserved their expressions and differed
by one binary64 unit in the last place in six values. These were the
against distance and five cap coordinates.

The original control stopped before the add-in registered. The owned
process closed normally. Visible licensed startup then succeeded, and the
documented operator recovery archived the original transport marker. The
restarted control used a new dispatch identity. The two terminal records
retain separate digests.

This evidence covers one source-bound held-out candidate. Whole-source
preservation, exact graph equality for both probes and public conversion
qualification remain open.

[Measured states, exact differences and process hashes](../../../../re/Fusion/LocalOracle/CircularSpanLifecycle/HeldOutAgainstRecovery.json) ·
[Original sign-in failure](../../../Gotchas/Research/Workers/Verification/HiddenFusionSignInCanBlockNativeJobs.md)
