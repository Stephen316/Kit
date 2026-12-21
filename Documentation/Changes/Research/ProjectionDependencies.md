# Freeze private projection capture dependencies

Before [reserving designs](ProjectionReservations.md), review a clean
private capture revision based on the controller. Register only the
private experiment there. Keep those designs out of the training checkout.
Use exact Git bytes in both trees, including line endings.

Add `registration_sha256` to the input manifest. Use an object mapping
these three repository-relative paths to the lowercase SHA-256 of their
reviewed private file bytes, including any file that remains unchanged.

- `re/automation/FeatureRecipeSpecs.json`
- `re/automation/InferenceGrid/FeatureSpecs.py`
- `re/automation/CaptureTools/Catalogue/Recipes/FeatureInsertRecipes.json`

The version 6 reservation binds the existing SOLIDWORKS source roster to
the controller's tracked bytes with those three approved substitutions.
Staging, controller receipt verification and final score publication check
the complete private path-to-hash map. A private revision alone cannot
authorize an unrelated change. Preserve older reservations and their
exclusions. Never clear a store to issue replacement evidence.

This covers the scheduled source roster. It cannot prove a running process
used those sources. The operator still reviews the registration changes,
host and admission, and independently verifies native receipts.

A Windows replay at `1200e827a5` rejected a changed verification helper
before enqueue. Missing, malformed and extra registration entries failed
before reservation. The private fixture compiled all four cases and
reproduced one disabled waiting job on restart with zero attempts.
No private measurement or native acceptance was obtained.
