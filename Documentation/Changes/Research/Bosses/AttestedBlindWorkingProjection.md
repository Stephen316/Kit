# Attested blind working-file projection

The working blind workflow now revalidates the frozen qualification and obtains
an exact native build attestation for each source before attaching a provisional
blind depth candidate to its owner. Sources without verified build evidence remain
held. Existing qualified proofs can be revalidated without new capture when the
owner budget is zero; an inactive workflow does not create a new proof.

The extrusion subprocess must receive the learning baseline. Optional
`blind_source_evidence` supplies pinned ProgressCapture receipt descriptors for
sources not covered by retained training evidence. Results remain provisional and
do not publish a production rule or establish native application acceptance.

Offline verification used a simulated qualified reader to confirm that an
attested owner receives a candidate while an unattested source is held. The
full native-name qualification and launcher path remain unverified; no native
capture was started.
