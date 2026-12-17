# SOLIDWORKS family audits

Adds `re/solidworks/RecipeDrafts20261217/Audits/Families/`: offline evidence, unresolved-field and implementation
audits for SOLIDWORKS catalogue families. These audits extend the six-family audits already under `Audits/`.

## Behavior

Research data only. No code, registry, planning, supervisor or production path reads these files. Each audited family
has an evidence index, an unresolved-field inventory and an implementation audit keyed by exact catalogue subfeature
ID. The first batch covers the sheet metal families (`sheetbase`, `sheetflange`, `sheetcorner`, `sheetflatten`) and
the sketch editing families (`sketchedit`, `sketchpattern`): 60 subfeature IDs in total. See the
[directory README](../../../../re/solidworks/RecipeDrafts20261217/Audits/Families/README.md) for per-family counts.

## Limitations

- No CAD capture, conversion or native acceptance was performed.
- `SupportMatrix.md` describes an older production revision and is recorded as a historical claim only.
- Open upstream pull requests are recorded as proposals, not support.
- 56 catalogue families still have no per-family audit.

## Verification

Run `python re/solidworks/RecipeDrafts20261217/Audits/CheckFamilies.py` from
the repository root. Two processes returned identical JSON for 21 audit
files, 115 indexed scopes, 362 blocker links and 470 unaudited scopes.
Removing a scope, adding a foreign blocker, changing a revision or changing
the catalogue bytes each caused a nonzero exit.
