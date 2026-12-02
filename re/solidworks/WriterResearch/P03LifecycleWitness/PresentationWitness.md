# P03 source-order presentation witness

This companion runs the same rectangular Boss edit, restoration, save, and fresh
read-only reopen protocol for four exact archive variants and the original
SOLIDWORKS-authored source. The second stock save supplies the read-only before
and after control in each phase. The four variants retain a single geometric
intent while varying two independently bound header fields.

| Case | Candidate SHA-256 prefix | Root history name | Self-reference title | Header sketch display |
| --- | --- | --- | --- | --- |
| Original source | `db1390` | `Part1` | `Part11` | false |
| Legacy | `29b581` | `P03IndependentRequestAudit` | `P03IndependentRequestAudit` | true |
| History | `49113a` | `Part1` | `P03IndependentRequestAudit` | true |
| Visibility | `7616a0` | `P03IndependentRequestAudit` | `P03IndependentRequestAudit` | false |
| Both | `167144` | `Part1` | `P03IndependentRequestAudit` | false |

These are typed **input archive** observations. The active native title comes
from `IModelDoc2.GetTitle`. The document display value comes from
`IModelDocExtension.GetUserPreferenceToggle(swDisplaySketches,
swDetailingNoOptionSpecified)`. The feature display value is the unmodified
`IFeature.Visible` integer for the verified `RectangleSketch` profile. The
collector never equates the feature value with the view preference, or the
active title with the ModelHeader root history name or self-reference title.
The active title can reflect the private scratch or restored filename. The
saved archive is decoded separately against the exact hash used by the fresh
reopen. The report retains individual unresolved observations and marks the
native history root itself unresolved.

The collector records presentation immediately after each clean open, after
the initial rebuild, after each width, height, and depth edit and restoration,
after a successful save, and before and after the fresh process rebuild. Each
sidecar binds to its raw observation, launch ticket, plan, exact input and
output archives, and verified process identity. The verifier reports measured
document display equality against the input or restored header only at the two
initial opens. Equality in one case is an observation about those exact bytes.
The full contrast requires the original source and all four variants.

See the vendor API reference for
[`GetTitle`](https://help.solidworks.com/2026/english/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IModelDoc2~GetTitle.html)
and the [document view setting](https://help.solidworks.com/2012/English/Api/swconst/DP_ViewToolbarMenu.htm).

## Prepare and verify offline

Run the following from the exact collector checkout with the repository Python
environment. The frozen directory contains the pinned `Manifest.json`,
`NativeRequestProof.json`, and the four named archive/request pairs. Use a new
output directory. No native dispatch occurs.

```powershell
python -I -B re/solidworks/WriterResearch/P03LifecycleWitness/PresentationWitness.py prepare --frozen $frozen --output $batch
```

The pinned corpus and frozen pairs produce `Batch.json` SHA-256
`0c4bb4890527a6519ae1803bdce397959fc9b3f415d4a6178a20c9011da3d294`.
Each case directory retains a plan, its binding, the exact candidate archive,
and the stock control. The original source has no writer request. The remaining
cases retain their individually pinned requests.

## Collect on the owner desktop

Use the shared SOLIDWORKS owner desktop, the registered 34.4.1.1011 image
identified in each plan, and a committed collector checkout matching the
supplied revision. Use the existing authorized PowerShell launcher and the
repository Windows dependencies. Collect one case at a time into a new private
output directory outside the collector checkout.

```powershell
$pins = (Get-Content (Join-Path $batch 'Batch.json') -Raw | ConvertFrom-Json).cases.$case
python -I -B re/solidworks/WriterResearch/P03LifecycleWitness/RunPresentationWitness.py --collector-revision $revision --witness (Join-Path $batch $case) --plan-sha256 $pins.plan_sha256 --binding-sha256 $pins.binding_sha256 --output $nativeOutput
```

The collector prints the case result and its digest, and retains the lifecycle
receipts, launch files, raw observations, sidecars, and restored archive.
Preserve the printed edit and reopen receipt hashes and each phase's
`presentation_sha256` for fresh offline verification from the same collector
revision. `--compile-only` takes only the committed collector revision and
requires the same authorized Windows PowerShell execution path.

```powershell
python -I -B re/solidworks/WriterResearch/P03LifecycleWitness/PresentationWitness.py verify --folder $nativeOutput --plan-sha256 $planPin --binding-sha256 $bindingPin --edit-sha256 $editPin --reopen-sha256 $reopenPin --edit-presentation-sha256 $editPresentationPin --reopen-presentation-sha256 $reopenPresentationPin
```

The two offline preparations produced identical plan and binding digests.
Both C# collector variants compiled against the installed 34.4.1.1011 interops
without changing the SOLIDWORKS process list. Static PowerShell parsing
confirmed that the default dispatch call matches the previous collector.
Direct launch of the script returned `AuthorizationManager` in the
preparation session. The exact native lifecycle and presentation observations
remain pending. This experiment supplies evidence about the scoped fixed
rectangle variants and does not qualify public conversion or material and
history preservation for general parts.
