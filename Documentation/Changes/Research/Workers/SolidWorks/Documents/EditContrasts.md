# Retained edit counterexamples

SW-AUTO-PIPELINE extends #741. Discovery part batches schedule a dedicated
decoder rule. Qualification, holdout and unmarked jobs skip edit inference.
Read edit_contrasts in CatalogueResult.json. The selector groups exact numeric
matches by recipe, parameter, encoding and transform. It ignores repeated
source hashes, compares matching timeline layouts and picks the retained
case removing the most alternatives while preserving at least one.
Contradictions require investigation. A singleton still needs independent
validation. Tied candidates require a distinct control or loader evidence.
No additional native capture is authorized or submitted.

At d2b2892c72 the controller process check selected the strongest of two
synthetic challenges and isolated both reserved modes. ReadSolidPins verified
310 files. CheckEditReplay.py with the Run36 root reproduced both angle
locations across twelve previously exposed saves, with zero distinguishing
steps and no qualification. See re/automation/Acceptance/EditDifferentials/Contrasts.json.
The replay refuses unknown snapshots before decoding. Run36 was originally
a qualification batch. These three exposed cases are discovery evidence only.
