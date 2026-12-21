# Projection source checks across private replay

Create a new [reservation](ProjectionReservations.md) with the reviewed
collector, parent checker and native verifier. Keep the approved capture
checkout in place throughout [scoring](ProjectionCustody.md). No new
command arguments are required.

Staging and scoring now compare those three files against the frozen
hashes. Each case must reproduce the controller's full capture source
manifest before verification. The publication transaction checks the
manifest again and includes its canonical digest as `source_pins` in the
score. Compare that digest to the staging receipt. Preserve existing
reservations and charges on failure.

At `a5103a8821`, a synthetic Windows controller replay with retained
training saves refused source drift immediately after the first verifier
and again at publication. Neither failure published a score. The final
fault injection substituted a synthetic exposure identity solely to reach
publication. The normal history check rejected reused training streams.
An older collector with internally consistent receipts also failed before
cohort claim.

These are point-in-time checks. A trusted checkout and independently
approved owner digest remain necessary. No live jobs, private archives
or native acceptance were exercised.
