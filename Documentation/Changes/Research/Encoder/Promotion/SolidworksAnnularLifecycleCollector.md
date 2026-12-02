# Collect SOLIDWORKS annular lifecycle evidence

The existing SOLIDWORKS catalogue authors the two frozen P05 holdout cases on
Top Plane and saves each of the four independent driving edits. Its second
owned process reopens every edit and measures the reconstructed solid.
The new continuation starts from the catalogue's immutable baseline A. Its
first owned process runs the four live edits against their actual sketch
and revolution owners, restores and measures the baseline after each change,
then saves it after the last restoration. Its next owned process opens the
new saved file, measures it before and after rebuild, and verifies its
archive digest. [Frozen requests](../../../../../re/solidworks/WriterResearch/AnnularLifecycleWitness/AcceptanceObligations.json)

The collector independently measures the stock part before restoration and
after final reopen. The verifier checks the original catalogue brackets,
driving ownership, sketch support, profile corners, native boss operation,
fixed world-Z axis, solid volume and center, and native diagnostics.
It requires four distinct ordered process identities per case and proof of
a clean exit for each. The ordinary catalogue routes remain available through
the same controller and Windows job. The annular phases use the existing
single-case launcher and reject batch or persistent-session invocation.

## Run on the designated native host

Use Python 3.14.6 from a clean checkout containing the collector. Set the
private host JSON's `verification_mode` to `fresh_process` and use the registered,
matching SOLIDWORKS executable and interop assembly for build `34.4.1.1011`.
Store all run files outside the checkout. The stock and executable digest
pins are in the frozen requests. Check the executable digest before the
catalogue dispatch. Existing controller sessions own the first two
phases; the continuation also takes the catalogue lock and uses the same
native mutex and Windows job boundary. [Native authoring procedure](../../Supervisor/Catalogue/CatalogueSampleAuthoring.md)

```powershell
$Revision = (git rev-parse HEAD).Trim()
$Witness = 're/solidworks/WriterResearch/AnnularLifecycleWitness'
$Collector = 're/automation/CaptureTools/Catalogue/SolidWorks/Annular/AnnularLifecycle.py'
$Catalogue = 're/automation/InferenceGrid/RunFeatureCatalogue.py'
$ArgsForCases = @(
    '--solidworks-catalogue', 're/solidworks/PlannerCatalog/Sources/FeaturePlan.json',
    '--solidworks-sha256', '4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1',
    '--author-samples', '--capture-mode', 'holdout',
    '--authoring-cases', "$Witness/AuthoringCases.json"
)
python -B $Catalogue @ArgsForCases --directory $NewPrivatePlan --prepare-only
python -B $Collector packet --source-revision $Revision "$NewPrivatePlan/AuthoringPlan.json"
$ConfiguredHost = Get-Content -LiteralPath $PrivateHost -Raw | ConvertFrom-Json
$Image = (Get-FileHash -LiteralPath $ConfiguredHost.executable -Algorithm SHA256).Hash
if ($Image -ine '200ac2597814daaead89c1de698a45341850fa2fe0d8c094debb316009e7ea7f') {
    throw 'SOLIDWORKS image differs from the frozen witness request.'
}
python -B $Catalogue @ArgsForCases --directory $NewPrivateNativeRun --solidworks-host $PrivateHost --native-ready
python -B $Collector collect --source-revision $Revision $NewPrivateNativeRun
python -B $Collector verify --source-revision $Revision $NewPrivateNativeRun
```

The continuation resolves both controller-accepted captures by sample ID and
report digest. It does not import historical P05 cases. A failed, pending or
routine-mode capture cannot authorize the continuation. If a native phase
fails, retain the attempt directory and restart with a fresh catalogue run.
Keep the continuation report and the listed receipts with the actual saved
archives. `verify` rereads the existing controller and native artifacts and
does not start an application.

## Verification boundary

The packet command verified two exact cases and the historical stock
bracket without a CAD process. Separate process invocations refused a
changed frozen packet, the discovery split, a substituted 134° case and a
missing second case. The PowerShell launcher and the changed C# sources
passed parser checks. The existing Python launcher assembled the original
single-case and batch first/second commands and both continuation commands
at an intercepted process boundary. Five existing paired and written recipe planning checks and two controller
submission checks passed. Synthetic transport records for both geometries
exercised the offline verifier. It rejected a missing edit, wrong axis owner,
reused process, forced cleanup and changed final archive. These records
remain local process checks.

Keep the offline packet and command assembly checks with the existing
shared catalogue and recipe integration suite. The existing Windows
native compile probe loads all catalogue program partials and therefore
picks up the new C# file. Native measurements remain on the designated
research owner and outside routine CI.

Native C# interop compilation and both lifecycle runs await the designated
owner of the pinned build. These requests cover vendor-authored research
sources. They establish no Kit output acceptance.
