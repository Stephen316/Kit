# Pinned assembly component-link replay

Native conversion acceptance is not established. These are offline SDK/CLI research reads, with no live vendor calls.

## Scope and binding

Task: `SW-AUTO-PIPELINE`, component-link subtask above PR #654 at `96d27e490578248136da2a778651bec342483ad4`.
The parent task owns register and project-card updates. This delivery does not change the ledger, supervisor, SDK grammar, production writer, or qualification guards.

[Replay.json](Replay.json) records the source revision, exact asset pins, SDK source digest, reader/tool digests, Python runtime, document hashes, receipt hashes, sizes, and per-linked-document evidence counts.
The code was measured as working-tree reader bytes above SDK revision `96d27e490578248136da2a778651bec342483ad4`; the recorded `tool_sources.SolidworksReader.py` digest binds those reader bytes exactly.
The source corpus revision is `74a0bc353421c25f7a6c539897baadf593a05766`.
The runs used Python 3.14.6 on native Windows.
No new binary-format field or loader rule is inferred here; existing SDK rules and their confidence remain unchanged.

## Observed results

Five readable assembly sources produced identical document and receipt hashes in independent CLI processes with different private staging roots.
The first collection contains a four-asset batch and a separate engine read; the second contains one five-asset batch.
The complete typed graphs, every linked source pin, all nested unqualified markers, and all component-document digests were also verified on the first collection.

| Source filename                               | Linked parts | Linked assemblies | Mates |
| --------------------------------------------- | -----------: | ----------------: | ----: |
| ENSAMBLAJE DE SEGURO DE ARBOL DE LEVAS.SLDASM |            2 |                 0 |     3 |
| Cylinder Head Assy 1.SLDASM                   |            5 |                 0 |   240 |
| Turbo Assy KF.SLDASM                          |           11 |                 0 |    65 |
| ENSAMBLE 3_IZQUIERDO.SLDASM                   |            7 |                 0 |   124 |
| Engine Assy KF EDIT 2.SLDASM                  |           41 |                 4 |   772 |

The larger engine artifact is 258,705,570 bytes; its receipt is 90,408,473 bytes.
Both remain below the existing publication limits.
Nested assembly documents retain deferred source markers; the flattened parent graph provides its separately pinned links.
This is not full component-semantic or native revision-match qualification.

## Refusals and retained gaps

- An exact case-insensitive filename query over the allowed pinned manifest found no `ENSAMBLAJE TURBO.SLDASM`.
  The current allowed `re/` corpus also has no file with that name.
  `ENSAMBLAJE DE MOTOR V8.SLDASM` returns status 1 for the missing nested mate source and publishes no output.
  `Turbo Assy KF.SLDASM` was not renamed or substituted for it.
- Removing `CUBIERTA DE SOPORTE DE ARBOL DE LEVAS.SLDPRT` from a copy of the manifest leaves its cached mesh inspectable.
  Its definition has `source_resolved: false` and an empty document ID; the other pinned part remains linked.
  The modified manifest is a refusal/partial-source probe, not a replacement corpus snapshot.
- Corrupting that part's manifest SHA-256 returns status 1 with `asset bytes differ from the pinned digest/prefix` and publishes no output.
- CLI conversion of the published small assembly returns status 1 for `UnqualifiedResearch` and creates no destination.
- The initial combined traversal exceeded one million evidence entries on the larger engine and published nothing.
  The final reader accounts for linked documents separately, retains their complete unresolved lists, and preserves the existing byte limits.

Portable completeness, retained source semantics, configurations beyond these exact matches, native editability, rebuild behavior, mass agreement, and target-application acceptance remain unqualified.
No original vendor path is used to fetch a missing source.

## Reproduce

From a trusted checkout, use the existing `python -m KitCli research --offline --root CHECKOUT solidworks` command.
Select the exact manifest asset paths below `re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/`.
Use `--batch` and repeated `--asset` arguments for the five table rows, with a different unused `--output` directory per process.
Keep the SDK, reader, manifest, and source Git objects unchanged between runs.

The recorded invocation of the evidence collector was:

```powershell
python -B re/solidworks/AssemblyLinks/RecordReplay.py --first .rescratch/AssemblyFinalBatchFirst --first .rescratch/AssemblyNestedFinalFirst --second .rescratch/AssemblyFinalBatchSecond --output re/solidworks/AssemblyLinks/Replay.json
```

The collector refuses unequal source sets or different document/receipt hashes.
Choose a new report path when repeating it.
The CLI process compatibility cases in `tests/CliResearch/SwReaderTests.py` use the existing complete-suite and Windows CLI execution paths.
The retained local observations do not replace PR CI or merge-group acceptance.
