# Automated SOLIDWORKS feature discovery

The registry repair dispatcher builds a feature census from the owner revision in
the registry summary. It groups uncovered types by insert family and attaches
their documented feature interfaces and candidate creation members to one ticket
per family. Coverage uses the same agent slots and attempt limits as repairs.
Capture and reader repairs claim available slots first.

Use [registry repair dispatch](RegistryRepairDispatch.md) to start the
dispatcher and integrator. Both commands accept `--api-docs` and default to
`D:/KitRuns/SW-AUTO-PIPELINE/SwApiHelp`. The dispatcher retains coverage tickets
under `Repairs/Coverage/` and their attempt counts in `Repairs/DispatchState.json`.
A family can receive another ticket when the remaining scope changes after a
handoff. Exhausted tickets with unchanged inputs keep their attempt count.

A coverage candidate appends recipe data and can extend the shared insert
builder or checker. The acceptance gates load the registry, validate the new
recipes, reject recipe-specific code, run API preflight with zero errors and
compile the capture library. Integration repeats the gates on the combined
owner revision and checks retained measurement replay before publishing through
`Repairs/Ready.json`. The next qualification handoff plans the new recipes,
including verified additions on handoffs with an explicit recipe selection.

The census records a reason and help source for each document-specific
exclusion. Types with undocumented insertion paths remain visible to discovery. Native qualification remains subject to capture
authorization and its configured allowance.

## Verification

The offline census found 79 covered and 109 uncovered feature types, with reasons
for all 81 exclusions. API preflight reported zero errors and 188 warnings,
and the capture library reported `compiled`.

A Windows smoke run used fake agents and a temporary Git remote. Two families
produced one accepted coverage ticket each against the same owner revision.
Integration combined both additions and published them in Ready.json.
A qualification handoff with an explicit recipe selection planned both new
recipes and the original selection. The generality gate rejected a checker
change that named a recipe ID. The fixture contained no retained native
measurements and did not invoke native capture.
