# Ignore superseded aggregate attempts during approval

The live positive-control review was complete, scope-matching and scored 4/5, but could not approve despite every current check passing.
GitHub's latest-per-suite inventory still included a cancelled older aggregate from a different suite on the same head.
The secondary CI-completeness scan treated that superseded aggregate as a current failure, even after the primary gate verified its successful replacement.

The primary gate now supplies the verified aggregate identity to the completeness scan.
Only older aggregate identities are skipped; every other native Actions check must still complete successfully or be skipped.
A newer aggregate identity invalidates the selected receipt and blocks approval until a fresh assessment can verify it.
Head, target, repository, trusted workflow and immutable attempt-evidence checks remain required.
This does not ignore current failed checks or relax the native merge-queue gate.

## Actual verification

The [read-only integration receipt](SupersededCiReceiptEvidence.json) records real GitHub checks and a downloaded immutable CI artifact for fixture head `be50a9f8c90c19ee52e45604c417bfae8b4b46d9`.
The original production gate returned false; the repaired gate returned true with trusted CI run `46256432880` and its exact head/base evidence.
Selecting the older aggregate identity remained rejected because a newer aggregate exists.
Historical negative head `c81bca0b2889b3e04d71beea2d7e4b780c4aa59b` remained blocked.
These probes used the production GitHub client and artifact parser without mocked responses, model execution, approval submission or status writes.
Black, explicit Ruff, steering and strict Mypy passed for the two changed Python sources.

The operating record also corrects the advisory cached-image blocker: hosted digest reuse already passed its third live trial.
Clean native approval is recorded in the [deployment receipt](CloudflareLiveDeployment.json), following an ordinary CI aggregate rerun.
Deployment of this permanent gate repair remains a separate acceptance requirement.
