# A new validation claim changes the discovery exclusion digest

The crossed-offset comparison includes a digest of its current exclusions.
An unrelated native claim, including a new independent validation case, can
change this digest while the sealed report, proposal, candidates and typed
observations stay identical. A validation plan keyed to the entire comparison
hash would then appear to belong to a different discovery.

Replay the sealed comparison and check current exclusions. Use the other
comparison fields to identify the discovery for the independent reservation.
Any changed report, proposal, candidate, scope or typed observation still
refuses replay. See the [qualification handoff](../../../../../Changes/Research/Inference/Offsets/WorkingOffsetQualification.md).
