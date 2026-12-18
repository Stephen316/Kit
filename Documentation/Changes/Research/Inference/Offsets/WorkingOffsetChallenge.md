# Working crossed-offset challenge

`WorkingOffsetChallenge.Attach(learning, reader, documents, run, save, digest)`
repeats the typed offset projection on strict working sources and records
one shared `OffsetChallenge.json` per working batch. It prepares the existing
[reviewed control](../../Supervisor/Catalogue/Scheduling/SwitchChallengeAuthoring.md)
with signed start offset −7.319 mm, blind depth 13.127 mm, and direction `1`
on the XY sketch. The requested native observation is reversed start offset
with forward extrusion on an unflipped sketch frame.

The planner checks normalized case, edit and variant tokens against the
frozen exposure store, catalogue plans, capture claims, relevant attempts
and validation reservations. A crossed case already owned by an active plan
or native receipt holds the new request. An isolated exact overlap advances
to the next bounded case, and exhausted overlaps hold the proposal. Failed
historical cases remain in the comparison history and their tokens remain
excluded. The [Run04 mixed batch finding](../../../../Gotchas/Research/Supervisor/CaptureGuard/Offsets/CrossedOffsetMixedBatchFailure.md)
records why those two earlier crossed cases do not supply a measurement.

The existing capture compiler and request validator check the chosen recipe.
The current guard can leave the request visible for review with no pending
dispatch. The planner makes no capture claim and does not change budgets,
qualify a switch, or admit evidence to the registry.

The [crossed-offset comparison](WorkingOffsetComparison.md) binds the
frozen candidates before capture and compares a sealed result when available.

At `0a7796b90a91376fbbb590473c6c4ebc35aeb749`, an isolated working reader
repeated the typed projection for owner 34 on a real offset-start archive.
An ordinary blind Boss triggered no challenge. Two planning runs produced
the same plan SHA-256
`e9d96f0234fdbe8a343e4de742efaf225c97235ac5636a6b60198a1a76241566`.
The reviewed preparation command reproduced normalized case SHA-256
`7518b861872e20563ec8a8ef9be4e90831a0a848ec929ad31c49e05255e543a4`.
The real guard held dispatch. A scratch token collision selected the next
case, and a scratch existing claim blocked a new proposal. A changed
working source pin refused planning. The process evidence SHA-256 was
`513c31e565f079af81f1a83c23cf04e55ddc5a70cc2583c9105fca056d3c1dd7`.
The SOLIDWORKS process inventory remained empty and the deployed guard
and configuration bytes stayed unchanged.
