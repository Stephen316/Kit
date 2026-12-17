# Native seed catalogue exit

The capture guard checks the six selected samples in the catalogue report before replaying their native checkpoints and bundles. Exit 2 with coverage_incomplete can proceed to replay when every selected sample completed its read or recorded unresolved decoding and has positive native evidence. The report must match the plan and list no supervisor failures. Qualification and holdout each require their own source-bound replay.

Run16 on 5b40d553f passed the original offline seed verifier. The six cases covered circle diameters of 10, 10.23 and 10.46 mm and body translations of 10, 10.29 and 10.58 mm. Both features retained unresolved portable semantics. The boundary fixture admitted a complete qualification and an unresolved holdout with verified native bundles. It refused missing, duplicate, substituted and unaccepted native cases.

The seed operator records the actual worker exit in SeedWorkerExit.json with the run, mode, source revision and catalogue report digest. Each seed entry seals both files. Under custody, install rereads both files, checks the exit and catalogue status, checks the supervisor result and compares the rebuilt entry before creating the archive.
