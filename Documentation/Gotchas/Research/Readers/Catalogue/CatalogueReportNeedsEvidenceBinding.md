# Native catalogue reports need an explicit decoder dependency

## Expectation

An accepted native capture can publish measured feature, sketch and mass observations tied to saved archive hashes.
The catalogue decoder might therefore appear to compare those observations automatically.

## Observed behavior

Capture workers published a `report` artifact, but decode jobs staged only the accepted receipt and native bundle.
The reader evidence always recorded `independent_source_inventory_and_native_acceptance_unavailable`.
The fresh capture reports inspected on 2026-12-04 exceeded the generic 1 MiB JSON input limit.
Filenames repeat across cases, so a report-wide filename lookup can attach observations from a different case.

## Workaround

Use the [bound report reader](../../../../Changes/Research/Readers/Catalogue/CatalogueNativeEvidenceBinding.md) for newly submitted jobs or isolated offline replay.
It selects the accepted bundle case before matching archive names and hashes.
The report has a 16 MiB bound and the existing structural limits.
Keep all comparison discrepancies and native-only gaps.
Bound source observations do not establish native output acceptance or full portable semantics.
