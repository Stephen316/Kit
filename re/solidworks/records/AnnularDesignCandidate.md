# D19 research design correspondence

The public design candidate binds D19's actual circular members, radius
parameters, fixed center and blind extrusion from the pinned #121 linked graph.
The normal SDK can reopen and validate its JSON. Native writing refuses the
unqualified candidate. The original source full and design JSON remain
available as separate disclosures.

## What the candidate binds

The [source evidence](AnnularSourceReadEvidence.md) pins the original fixture
and traces both radius rows, their displays and their contour chains. The
candidate cross-checks the linked archive's Front datum and its full frame
against the existing public support before projecting the operands.
It preserves the source's sketch, entity, timeline, and parameter IDs.

| Existing public owner | Recovered value |
| --- | --- |
| `sldprt:parameter:26:D1` | 23.719 mm, radius constraint on arc slot 0 |
| `sldprt:parameter:26:D2` | 11.137 mm, radius constraint on arc slot 1 |
| `sldprt:parameter:34:D1` | 11.731 mm, blind extrusion along the support normal |
| Existing center marker | Fixed constraint on the actual shared native center |
| Profile 26 | Two closed loop members, in outer-to-inner design order |

The two circle IDs now identify non-construction geometry in the candidate.
The new fixed relation references the existing point ID. Each existing radius
constraint references its actual circle and retains its parameter ID. The
candidate retains the typed source spans in provenance. The native sketch-chain
order remains in the typed disclosable record, independently of the outer-to-inner
design order. The existing public body, configuration, selections, and support
objects remain identical to the validated source design.

The D20 report independently witnessed two circles with distinct center slots
and fails the shared-center rule. The #121 ControlCircle and D01CircleRadius
reports each fail the member count. D21EightCircles also fails the member
count. These negatives use byte-pinned native-correlated graph reports, not
replayed D20 or control archives. No P05 inputs are part of this candidate.

## Reproduce the private disclosure

Use the normal research Python environment and the trusted #121 archive
checkout at `9e622542ab662366a47eb45f7b4761c2e5682694`. Supply a new output
directory. A sparse checkout can use a separate `--inputs-from` path to the
exact fixture.

```powershell
python -B re/solidworks/records/BuildAnnularDesignCandidate.py --reader <exact-PR-121-checkout> --output <new-private-directory>
```

- `SourceFull.json` contains the public native read with the SDK's default
  B-rep and tessellation settings.
- `SourceDesign.json` contains the public native design read with those two
  projections disabled.
- `CandidateDesign.json` contains the research-only candidate. It retains
  `kit.research_read_status: unqualified` through public JSON readback.
- `TypedOwners.json` contains the exact typed archive owners and the
  native-correlated controls.
- `Unresolved.json` records the remaining native reconstruction, source
  corpus, presentation, and body ownership limits.
- `Receipt.json` binds each disclosure to its SHA-256 and records the
  stable correspondence, analytic source partition, and native write
  refusals. The writer attempts leave an existing file and stream intact and
  create no missing destination.

Only the selected archive owners are projected. Native output, native edit
and rebuild, additional independent nested-ring sources, and complete native
source correspondence remain separate gates. The output files are
experiment disclosures. Keep them outside version control.
