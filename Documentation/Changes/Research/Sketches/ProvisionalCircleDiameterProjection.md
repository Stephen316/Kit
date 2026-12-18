# Provisional circle diameter projection

`SketchCircleProjection.FreezeCandidate` turns a training-only P02 circle
candidate into a pinned compact program, excluding all training and challenge
archives and resolved streams. `Project` applies that program to a hash-pinned
working part using the pinned strict SDK. It requires a unique circle owner,
driving-diameter operand, typed scalar span and matching decoded circle geometry.
Ambiguous owners or missing operands hold the result. The decoder does not read
retained native receipts.

The caller supplies the source build; this is an assertion, not an attestation.
The result is provisional and does not publish a production rule or establish
native conversion acceptance. Independent unexposed validation remains needed.

In a fresh offline process, the P02 working probe yielded a provisional diameter
of 0.0287142 m. The neighboring P01 rectangle was held. Changed program and build
pins were rejected. These are previously exposed research probes, not independent
validation. No native capture was started.
