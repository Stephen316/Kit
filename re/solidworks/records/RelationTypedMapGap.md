# Relation and Notes typed-map gap

This finding is bounded to the generation-19000 reader at
`1a79a30326a9d241f4a913b9d3ac23ccf77114a8`. It does not add a decoder.

## Dispatch and existing evidence

`ReadConfigMut` uses `MakeConfigCtx`, `ReadCfgBodyMut`, `ReadBodyMut`,
`CheckBodyMut`, and the `KPartSchemas` and `KPartLayouts` tables. The relation
manager admits schema 1, but `moRelation_c` is absent. `CheckRelMember` also
refuses nonempty, unqualified relation lists. Adding that class alone would not
complete the configuration map.

The older [equation finding](Equations.md) records a relation string, six
following bytes, side objects and dimension or global-variable chains. On the
observed constant, its `u8, u32, u8` interpretation of those six bytes is
byte-equivalent to `u16, i32`. The modern P04 loader evidence in
[P04AtomWalk](P04AtomWalk.md) identifies the latter read sequence. This does
not establish the field sequence or legal domain for other relation variants.

[P04SketchGap](P04SketchGap.md) records nested relation sides, operators,
dimension wrappers, local components and two sketches, with witnessed return
positions for baseline A and YZ. `Config/CutConfig.py` walks two centering
equations with expression, count, dimension and owner checks. It uses
`ArchiveCursor` and returns a cut-specific model, not the `ArchiveNode` graph
and shared `ArchiveMaps` snapshot needed by the typed reader. It also reads
some fields only for validation without preserving their values. Its success
cannot substitute for a lossless typed graph.

`moNotesAreaFtrFolder_c` already has schema-1 saved-source layouts, nested
folder fields and virtual slots in `SavedLayouts.py` and `SavedAuxFields.py`.
[ResolvedCabinet](../WriterResearch/ResolvedCabinet.md) and
[VersionedRuns](VersionedRuns.md) describe the nested sibling and four trailing
scalar reads. `MakeResolvedCtx` exposes those layouts only when
`ReadSource=True`. `ReadNativeLink(..., ReadSource=None)` selects the mode
from the configuration manager suffix. The local `refs/upstream-pr/*` refs
contain no `moRelation_c` entry in the archive body-layout tables. Several
already contain the saved Notes layout. This is not a claim about all remote
branches.

## Observations

The pinned ranking identifies eleven P04 files: two repeat saves, six
single-parameter edits, a plane edit, a termination edit and an inch save.
All eleven reach the unsupported relation class through automatic and explicit
saved-source typed links. The existing cut-specific reader completes all eleven
configuration walks with two equations and next map index 230. Baseline A and
YZ agree with their previously witnessed manager returns. These are disclosed
development controls, not held-out qualification.

The four ranked Notes files are `SavedEdit20261207/Cases/Case04` through
`Case07`, not the other fixture locations suggested by the ranking summary.
Their typed configuration maps complete. Automatic resolved reading refuses
Notes, but explicit saved-source reading completes with manager suffix 0 and
next map index 302 in each. An in-memory experiment added only the existing
Notes/folder layouts, schemas and Notes virtual slots to the automatic context.
It reached the same two Notes node boundaries as saved-source reading in all
four files, then refused `alternate moAtomFeature_c Branch` in each. It did not
change repository code. A changed hold reason is not a completed typed read.

## Decision and next evidence

Do not admit a partial relation body or select the entire saved-source mode
from a class name or suffix alone. The relation path needs typed layouts and
preserved fields for its recursively reached sides, operands, wrappers,
components and sketches, plus a qualified nonempty manager check. Its map must
retain class and object identities across both streams. Compare each typed body
return and map transition with the recorded native pointer witnesses, including
both relation returns. Test alternative operand counts and dimension and
global-variable branches. A loader read or independent controlled capture that
changes the six-byte state can distinguish field boundaries and legal values
beyond the constant observed here.

For Notes, compare the full automatic and saved-source grammars and identify a
source-derived condition that safely selects every changed branch, including
`moAtomFeature_c`. Validate present and absent siblings and the four scalar
boundaries against a native trace. Matching node spans in four files do not
justify enabling the complete saved mode for other files.

No production files changed. There is no candidate reader for the requested
full-corpus neutral-document and typed-hold comparison or candidate
corrupted-body acceptance. The negative checks below exercise the existing
cut-specific path only. Truncation and insertion are rejected by its enclosing
split-length check, not independently by a new relation-body reader. Native
acceptance remains unestablished.

## Reproduce the observed baseline

Use `/tmp/final/Ranking.json` and its pinned source paths. Run this command from
the checkout at the revision above. It checks the selected source hashes. It
does not open reserved V8, P05 or hidden-canary files.

```sh
PYTHONPATH="$PWD/src" /tmp/py314/bin/python -B - <<'PY'
from pathlib import Path
from hashlib import sha256
import json, struct
from convert.adapters.solidworks.Archive.Config.ReadPartConfig import ReadPartConfig
from convert.adapters.solidworks.Config.CutConfig import ReadCutConfig
from convert.adapters.solidworks.Config.OrdinaryMap import ReadRelEntry
from convert.adapters.solidworks.Config.RootLayout import LoadPartLayouts
from convert.adapters.solidworks.Container.Archive import ReadTag
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

ranking = json.loads(Path('/tmp/final/Ranking.json').read_bytes())
for name in ('moRelation_c', 'moNotesAreaFtrFolder_c'):
    reason = f'unsupported SOLIDWORKS body class {name} schema 1'
    row = next(row for row in ranking['ranked'] if row['reason'] == reason)
    counts = {}
    for digest in row['usable_sources']:
        source = Path(ranking['parts'][digest]['paths'][0])
        raw = source.read_bytes()
        assert sha256(raw).hexdigest() == digest
        archive = SldprtArchive.from_bytes(raw)
        try:
            ReadNativeLink(archive, 0, ReadSource=None)
        except ValueError as error:
            assert str(error) == reason
            counts['automatic holds'] = counts.get('automatic holds', 0) + 1
        else:
            raise AssertionError('unexpected automatic typed success')
        if name == 'moRelation_c':
            blob = archive.require('Contents/Config-0')
            cut = ReadCutConfig(blob, 19000)
            assert len(cut.Equations) == 2 and cut.RelationNext == 230
            counts['bounded cut walks'] = counts.get('bounded cut walks', 0) + 1
            if source.name.endswith('baseline-a.SLDPRT'):
                baseline = blob, cut
        else:
            ReadPartConfig(archive)
            link = ReadNativeLink(archive, 0, ReadSource=True)
            assert link.ResolvedValue.ContextValue['cmgr_f658'] == 0
            assert link.ResolvedValue.MapValue.CounterValue == 302
            counts['explicit saved walks'] = counts.get('explicit saved walks', 0) + 1
    print(name, counts)
blob, cut = baseline
manager, _ = ReadRelEntry(blob, LoadPartLayouts(), (2,))
start = manager.offset + ReadTag(blob, manager.offset).size
end = cut.Equations[0].EndOffset
for name, data in (
    ('truncated', blob[:end - 1]),
    ('extra-byte', blob[:end] + b'\x42' + blob[end:]),
    ('wrong-count', blob[:start] + struct.pack('<H', 3) + blob[start + 2:]),
):
    try:
        ReadCutConfig(data, 19000)
    except Exception as error:
        print(name, type(error).__name__, str(error))
    else:
        raise AssertionError(f'{name} was accepted')
PY
```
