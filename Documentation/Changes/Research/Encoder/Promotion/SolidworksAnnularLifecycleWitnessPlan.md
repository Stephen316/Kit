# Freeze independent SOLIDWORKS annular lifecycle requests

Two new SOLIDWORKS source requests use the documented P05 annular revolution
recipe. A full ring uses inner radius 3.25 mm, outer radius 8.75 mm and height
16.5 mm. A 135° annular sector uses inner radius 1.75 mm, outer radius 7.25 mm
and height 9.5 mm. Both use a fully constrained Top Plane profile around the
fixed world +Z axis. [Authoring requests](../../../../../re/solidworks/WriterResearch/AnnularLifecycleWitness/AuthoringCases.json)

The requested cases have new native authoring lineages and remain in the
holdout split. The historical P05 captures stay reserved. The P03 discovery
source, source-order package and synthetic Front-plane prisms retain their
separate provenance. [Corpus split](../../../../Reference/Research/PinnedCorpus.md#holdout-boundaries)

The [frozen obligations](../../../../../re/solidworks/WriterResearch/AnnularLifecycleWitness/AcceptanceObligations.json)
specify a licensed SOLIDWORKS `34.4.1.1011` installation, an exact stock control,
four independent driving edits and the expected volume and center for each edit.
Check the native feature tree and ownership, load and rebuild diagnostics,
one solid, the restored baseline after every edit and the measured reopen of
each saved edit. Require healthy before and after stock measurements. The
catalogue saves baseline B before the edit loop. A separate native save after
the final restoration and its fresh-process reopen remain an acceptance obligation.

Prepare the packet from the pinned collector checkout with Python 3.14.6. Use
an unused directory outside the checkout. Compare the output with the
[prepared plan pins](../../../../../re/solidworks/WriterResearch/AnnularLifecycleWitness/PreparedPlanPins.json)
before handing the cases to the designated native owner.

```powershell
python -B re/automation/InferenceGrid/RunFeatureCatalogue.py `
  --solidworks-catalogue re/solidworks/PlannerCatalog/Sources/FeaturePlan.json `
  --solidworks-sha256 4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1 `
  --directory $NewPrivatePlan --author-samples --capture-mode holdout `
  --authoring-cases $FrozenAuthoringCases --prepare-only
```

The existing [catalogue authoring procedure](../../Supervisor/Catalogue/CatalogueSampleAuthoring.md)
describes the private native host file and exact process ownership requirements.
For native collection, the owner uses the same cases and collector revision
with a new output directory, the verified `--solidworks-host` file and
`--native-ready` in place of `--prepare-only`. The preparation step produces
requests for vendor-authored source parts. Native source receipts and a Kit
writer candidate for these exact requests remain unavailable.

Two offline preparations produced byte-identical plans with exactly the two
requested cases. The discovery-mode attempt refused both holdout requests
before it published a plan. The preparer checkout excluded the historical
P05 captures. An independent numerical check matched both baseline and all
eight edit expectations. These checks launched no CAD process.

The [annular continuation](SolidworksAnnularLifecycleCollector.md) implements
the final restored save and separate fresh-process reopen.
