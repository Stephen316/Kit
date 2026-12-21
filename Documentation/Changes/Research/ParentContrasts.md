# Discover missed parent switches

Run the offline comparison from a research checkout with Python 3.14.
Supply an unused output path and a clean, trusted reader checkout.

```powershell
python -IB re/automation/InferenceGrid/Authoring/Independent/ParentContrasts.py manifest.json C:/Reader contrast.json
```

The manifest holds `reader_revision`, the absolute scalar catalogue path in
`catalogue`, its `catalogue_sha256`, and `reports` mapping each recipe name
to the SHA-256 of its retained `structure.json`. Stage each report and both
baseline archives in a directory named for the recipe beside the manifest.
Use trusted, previously exposed training controls only. The command checks
report pins and archive digests against both file inventories. It does not
authenticate the original native session or update the exposure ledger.

The comparison uses named parent sets from both repeated saves. It pairs
matching build and collector contexts with one changed string in the
compiled inputs, excluding recipe identity and its digest. Both alternatives
must exist in the active feature inventory. The measured parent set must
replace exactly one name with the other. The decoded comparison uses explicit
timeline inputs. A matching switch alone cannot qualify the entire graph.

When the alternatives differ only in name, the SOLIDWORKS adapter swaps
their setup order and compiles proposal programs through the existing
feature insert descriptor. This tests whether creation order explains
the result. The programs are unregistered and cannot authorize capture.
A change also present on a common parent remains visible but does not
generate a second experiment. See [parent attribution](../../Gotchas/Research/ParentSwitch.md).

## Verification

Two isolated runs with reader `2db4199026dc3fbc68c81fa218b1bed62eab7e1e`
produced byte-identical reports from five projected curve recipes and ten
retained archives. Two input changes produced three missed timeline
switches and four proposals. Each proposal changed only setup order in
the operation. A wrong receipt pin and an empty exposure roster both
failed without output. No proposal was executed in SOLIDWORKS. No rule
was published and no independent acceptance was measured.
