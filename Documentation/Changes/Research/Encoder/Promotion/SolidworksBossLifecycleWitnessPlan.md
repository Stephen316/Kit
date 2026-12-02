# Prepare a controlled SOLIDWORKS P03 lifecycle witness

The [offline preparation](../../../../../re/solidworks/WriterResearch/P03LifecycleWitness/PrepareSourceOrderWitness.py)
replays the exact source-order P03 candidate and prepares two independently
authored Front-plane blind bosses with asymmetric dimensions and opposite
extrusion directions. It uses the existing research constructors and strict
Boss witness verifier. [Held-out intent inputs](../../../../../re/solidworks/WriterResearch/P03LifecycleWitness/HoldoutIntents.json)

Use the source-order replay checkout at `6666c84e819b6de6d5affabff86057c75fbfa2bf`,
the retained specimen directory, and a trusted checkout containing the native
witness verifier. The offline run uses Windows Python 3.14.6 with zlib-ng.
Choose a new private output directory.

```powershell
python -B re/solidworks/WriterResearch/P03LifecycleWitness/PrepareSourceOrderWitness.py `
  --replay-root $ReplayRoot --specimen $Specimen --collector-root $CollectorRoot `
  --output $PrivatePacketRoot
```

The constructor publishes through an atomic hard link on the output volume.
[Windows sandbox publication gotcha](../../../../Gotchas/Research/Workers/SolidWorks/Verification/WindowsBossWitnessHardLink.md)

For `SourceOrder`, preparation checks request SHA-256
`d460d8352b7e34526a5e95d451d5671454d8b30d8ef96e5adf90111d67812a49`
and reproduces candidate SHA-256
`29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a`.
The case binds SOLIDWORKS `34.4.1.1011`, the measured stock control, ordered
feature and driver owners, and these one-factor expectations.

| Stage | Dimensions (mm) | Volume (mm³) | Center (mm) |
| ----- | --------------- | ------------ | ----------- |
| Baseline and each restoration | 40 × 20 × 10 | 8,000 | (20, 10, 5) |
| Width edited | 41 × 20 × 10 | 8,200 | (20.5, 10, 5) |
| Height edited | 40 × 23 × 10 | 9,200 | (20, 11.5, 5) |
| Depth edited | 40 × 20 × 12 | 9,600 | (20, 10, 6) |

The [paired stock capture](../../../../../re/automation/PairedCaptures/P03/solidworks-db1390476325/measurements.json)
provides independent edit and restoration observations. The [earlier exact-candidate run](https://github.com/TryUniCAD/Kit/pull/338)
measured the candidate's open, rebuild, depth edit, save and fresh reopen.
The [separate width and height lifecycle run](https://github.com/TryUniCAD/Kit/blob/0be0305a60a69158c356b9ba5718206172cfec7d/Documentation/Changes/Research/Workers/SolidWorks/Verification/SolidWorksConstrainedBossWidthHeightLifecycle.md)
subsequently measured both edits and their restorations on those exact bytes.
The four changed and restored saves reopened in fresh native processes. The
separate run does not qualify the held-out plans below.

The forward holdout starts at 43.25 × 17.75 × 9.5 mm. The reverse holdout starts
at 27.75 × 24.25 × 11.5 mm and extrudes in negative Z. Each case has a separate
width, height and depth edit. A third intent with a 43.125 mm width confirms the
portable constructor's existing two-place display refusal and leaves no output.
[Portable Boss candidate limits](../../Writers/SolidWorks/Metadata/SolidWorksPortableBossCandidate.md)

The designated native owner can run the existing witness collector from a
pinned checkout. Pass the selected packet's full plan digest and a fresh output
path outside that checkout. The collector requires the registered licensed build
and no pre-existing SOLIDWORKS process. It binds the installation, measures
controls around both phases, edits and restores all three drivers, saves the
restored part and checks a fresh reopen. Keep every failure and receipt with
its case. This scope leaves separate edited-state saves and reopens for further
verification.

```powershell
python -B re/automation/RunSolidWorksBossWitness.py `
  --collector-revision $CollectorRevision --witness $Packet `
  --plan-sha256 $PlanSha256 --output $NewNativeOutput
```

Inspect `OfflinePlanVerification.json` for the expected dimensions, volume,
center and digest of each plan. Each offline report retains
`native_observations_verified: false`. Public writer and whole-source conversion
qualification remain open.

The [frozen offline result](../../../../../re/solidworks/WriterResearch/P03LifecycleWitness/OfflinePlanPins.json)
records three verified plans and the display-halfway refusal. A second replay of
the exact source-order specimen produced the same candidate, generation and
plan digests. Fresh verifier processes accepted all three plan pins and refused
a contradictory digest.
