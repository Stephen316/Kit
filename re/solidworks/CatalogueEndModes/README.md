# Catalogue midplane termination

Task: `A04-MidplaneTermination`; owner: Codex; branch:
`codex/solidworks-catalogue-gap-repair`; base: `734bdc6c3`.
Delivery is [PR #469](https://github.com/TryUniCAD/Kit/pull/469). No native session was started by this task.

## Existing knowledge and defect

The native vocabulary in `Core/Topology.py` already maps blind to 0 and mid-plane
to 6. `re/solidworks/records/Resolvedfeatures.md` section 5 records the controlled
baseline, reversed, and midplane contrasts. The current native authoring verifier
`re/automation/CaptureTools/Catalogue/SolidWorks/CheckProgramOps.py` independently
checks the API readback `end1 == 6` for midplane extrusions.

This task adds no native grammar inference. It repairs the public projection,
which normalized only code 0, exposing code 6 as `native:6` and false symmetry.
The existing code vocabulary is confirmed within the recorded scope. Complete
source interpretation and native target conversion remain not found.

## Source-bound evidence

The fresh catalogue store retains these two independent native capture reports:

| Role | Report SHA-256 |
| --- | --- |
| First batch | `ce32d0f252a794f10162c3eb6e74bd6d3831e04aefd95aa70e06938db9a0b8ff` |
| Independent batch | `0be3503c6d36b88cf5d4c2c6ac158bb2c078041884f1d94d9b9f581dafc8d244` |

Each contains eight freshly reopened midplane archives. Native feature data
includes the operation type, end1, depth1_m and parent identity. The independent
batch changes the depth edit from 16 mm to 7.35 mm. Variants include XZ/YZ planes
and inch display units. Both batches were reserved from deriving this existing
code map. Source hashes, matching bundle identities, measured values and neutral
hashes are retained in `Candidate.json` and `Baseline.json`.

`Fixtures/Evidence.json` binds four regression archives to their measured source,
capture result, bundle and report hashes. These are native CAD controls permitted
under the research artifact policy, not production writer inputs. No proprietary
vendor software, SDK implementation, or decompiled listing is included.

## Reproduce the offline comparison

Use the existing locked Python runtime and the capture's store path. This script
reads the ledger with `mode=ro`, validates content-addressed objects, and selects
archives through the exact accepted case and bundle. Repeated filenames are not
global identities. No CAD application is contacted.

```powershell
python re/solidworks/CatalogueEndModes/ReplayMidplane.py --store <capture-store> --report ce32d0f252a794f10162c3eb6e74bd6d3831e04aefd95aa70e06938db9a0b8ff --report 0be3503c6d36b88cf5d4c2c6ac158bb2c078041884f1d94d9b9f581dafc8d244 --output <unused-report-path>
```

The candidate passed all sixteen observations and deterministic repeat reads.
Baseline runtime `0f151e86505684667b610f03a4f25ca50dbb7fd9` passed the same verifier
with `--expect-native`, demonstrating sixteen retained `native:6` observations
with false symmetry. The baseline module was imported before running the verifier;
its runtime checkout was not modified. Candidate replay used the isolated source at `49c84c49524b73f1032c80e23545b2e9e1a373cd`.
The machine-readable candidate receipt binds that revision and the complete Python source digest.

Four public-reader integration cases passed from the candidate source path.
They cover ordinary, inclined, inch and independently edited native controls,
including typed JSON reconstruction. The first pytest invocation selected the
preexisting editable installation and reproduced all four baseline failures.
Selecting candidate `src` through `PYTHONPATH` produced four passes.

## Remaining work

Every replay retains `portable_complete: false` and
`native_acceptance: not_established`. Native-only definitions, retained bytes,
unqualified direction/frame operations and informational diagnostics remain.
The catalogue decoder does not yet bind the independent capture report to its
reader receipt. That is a separate source-evidence join, not permission to remove
the unconditional qualification gap from `ReaderEvidence.py`.
Unknown termination codes still retain `native:` values. Native-only folders,
principal planes and sketch references require their own semantic ownership work.
The 575 authoring-recipe gaps require new executable authoring programs, not a
termination map. Shared CI, configured review and queue acceptance are separate
from these offline measurements.
