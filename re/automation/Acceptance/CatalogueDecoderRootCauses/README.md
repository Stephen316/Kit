# Preserved catalogue decoder root causes

This workflow reads the accepted native and decoder result/report object hashes from preserved controller stores.
It groups the original 70 samples and 606 archives without starting a native worker or modifying a store.
It authenticates bundles through the existing ReadBundle and BindNativeEvidence pipeline.
PublicDocument performs two public SDK reads per archive, and ReaderEvidence/CompareDocument retain unresolved status.

The bounded fix is only absent chamfer termination metadata, not a chamfer semantic decoder.
Actual unknown codes, required termination absence, raw bytes and every other field remain visible.
Strict before-after comparison independently recomputes the original, expected and candidate semantic fingerprints using the SDK JSON codec and SemanticShaTwo.
A hash is never discarded to accept a mismatch.

## Reproduce

Use the pinned baseline024a053702ec3cbeb8a2f10a6baa28fef8f81148, original preserved programme roots and an unused output outside all inputs:

```powershell
uv run --locked python -B re/automation/Acceptance/CatalogueDecoderRootCauses/Probe.py --baseline-root C:/Trusted/Baseline --run D:/KitRuns/ContinuousCatalogue20261205/Catalogue --run D:/KitRuns/FilletQualification20261205/Catalogue --run D:/KitRuns/ChamferQualification20261205/Catalogue --output D:/NewDecoderProof
```

The enrolled complete-suite boundary is tests/Research/Inference/Scope/CatalogueDecodeTests.py.
Set KIT_CATALOGUE_DECODER_CORPUS=retained-programmes on the owning Windows corpus host.
It transports baseline bytes directly from pinned Git objects and validates tree/blob identities and file hashes.
Hosted workers without this private corpus skip explicitly; no new runner/workflow is introduced.

Original failed setup/archive transport attempts and the first strict derived-hash mismatch remain separate from successful evidence.
The published evidence is under re/acceptance/CatalogueDecoderRootCauses; full raw documents and native bundles stay in task-owned private proof directories.
All documents remain unresolved and portable_complete false. Broader mode/angle, ownership, properties, inventory and native target acceptance remain unfinished.
