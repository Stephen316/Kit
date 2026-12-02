# Capture matched SOLIDWORKS annular sweep directions

Two prospective native sources use the same Top Plane rectangular
meridian, fixed world +Z construction axis, 3.25 mm inner radius,
8.75 mm outer radius, 16.5 mm height and 135° sweep magnitude. The only
different construction argument is the official `FeatureRevolve2`
`ReverseDir` flag.

| Case | Expected volume (mm³) | Expected surface (mm²) | Expected centroid (mm) |
| --- | ---: | ---: | --- |
| Forward | 1282.9478999097319 | 803.5353454107791 | (1.9267185978871404, 4.651510169895608, 8.25) |
| Reversed | 1282.9478999097319 | 803.5353454107791 | (1.9267185978871404, -4.651510169895608, 8.25) |

The capture resolves the native revolution's actual selected sketch segment
and checks its identity against the meridian construction member and
its fixed relation. Native readback must independently agree on the
angle magnitude, direction bit, unsigned model measures and signed Y
centroid and volume first moment. Each initial source should contain
one solid with six faces, twelve edges and eight vertices. This is a
prospective topology check. A zero, inverted or nondiscriminating readback
is unsuccessful even if the native direction bit agrees.

The established catalogue first and second phases separately author and
reopen each case. They measure four independently changed drivers, their
restorations and the saved edits on reopen. Each source retains an unchanged
rebuild resave and before/after stock checks. The verifier hashes the
whole saved archive roster and binds the two independent process lifetimes
per case. The four lifetimes must all differ. [Frozen geometry](../../../../../re/solidworks/WriterResearch/AnnularLifecycleWitness/GeometryControlObligations.json) · [Native revolve API](https://help.solidworks.com/2024/english/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.ifeaturemanager~featurerevolve2.html)

## Prepare and inspect the private packet

Use an unused short location outside the source checkout. The collector
renders the existing P05 launcher from published revision
`01d7a652a849adee76c962c5221d6cf00307e910`. Its private overlay accepts the
reverse flag and adds an observation hook. The generic catalogue, original
P05 holdout, concentric and annotation packets keep their own routing and
pins.

```powershell
$Collector = 're/solidworks/WriterResearch/AnnularLifecycleWitness/SignedSweepCollector.py'
python -B $Collector prepare $NewPrivateRun
python -B $Collector check $NewPrivateRun
python -B $Collector collect $NewPrivateRun --host $FreshHost
python -B $Collector verify $NewPrivateRun
```

Only the designated owner with the exact `34.4.1.1011` installation
runs `collect`. It uses the existing catalogue Windows job and native
mutex. The two pinned cases prepare offline and the verifier refuses
missing native receipts. All 17 overlay sources compiled against the
installed 34.4.1.1011 managed reference assembly while the SOLIDWORKS
process list stayed unchanged. Native collection remains pending. The
exact publication receipts from
the principal partial, thin and alternate end-mode PRs retain their
separate scopes. [Principal #244](https://github.com/TryUniCAD/Kit/pull/244) · [Thin #247](https://github.com/TryUniCAD/Kit/pull/247) · [End modes #248](https://github.com/TryUniCAD/Kit/pull/248)
