# Catalogue native readback

A completed capture proves that a set of archives was produced. To test
decoder behavior separately, run the [offline command](../../../../Tasks/ResearchCommandLine.md#compare-retained-solidworks-reopens)
against the original single-case desktop checkpoints. Use a trusted run
and checkpoint ID. The local ledger is part of the trust boundary.

The verifier checks both process owners, the [stock checks](../../../../Gotchas/Research/Offline/Readback/RetainedControlReopen.md),
the checkpoint hashes and the exact bytes in the completed controller bundle.
It runs two strict public SDK reads per archive and requires identical JSON.
The expected values come from the second SOLIDWORKS process. They never
enter the SDK. No live CAD session, new capture or board write is involved.

The report compares active configuration, modeling features and suppression,
body count, driving names, roles and lengths, support frame and world curves.
P02 adds circle profile, diameter binding and area. P03 adds blind depth,
direction, volume and centroid. Numeric comparisons use the existing
absolute tolerance of 1e-6 and relative tolerance of 1e-9 in report units.
The report retains unresolved reader findings. Metadata-only timeline rows,
full topology, arbitrary recipes and writer acceptance remain outside scope.

## Process evidence

Verifier `42d01ff2a4acd316b4e26d575550321c5ccf6195` returned exit 3 for
the original reader on Run32 checkpoint
`da6f753fe6fcb576178e624c3f575975174fd5b9cf69de2b5467e5ee6ec8ba38`.
Four of five archives differed. Two separate Run35 cases with reader
`6e6de85af6f0dac842b4b5fcda8f15d63df6dd0e` matched all ten reopened
archives. A modified checkpoint, repeated identity and occupied output
were refused without publishing or replacing a report.

Run31 reader `9db3c296b6c0f2813d1b26a0f9000dddf34cee73` matched all
152 archives from 19 single-case P03 checkpoints, including changed
dimensions, reversed direction and alternate units.

Run32 reader `e8cfc1f6ccdf702aa1c9705a046fe631ba7e05c0` matched all
640 archives from 128 P02 checkpoints, including six previously failing
whole-number displays. These two runs together cover 22 capture batches
and two feature scopes. Field matches do not establish feature completion.
A local combination of the [circle](https://github.com/TryUniCAD/Kit/pull/617),
[rectangle](https://github.com/TryUniCAD/Kit/pull/618) and
[property](https://github.com/TryUniCAD/Kit/pull/619) rules also matched
16 Run31 and 15 Run35 archives. These smoke checks overlap the earlier set.
