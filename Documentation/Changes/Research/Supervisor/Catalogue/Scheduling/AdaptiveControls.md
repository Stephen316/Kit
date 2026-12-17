# Adaptive controls and measured research reads

This extends [supervised research](AutonomousResearch.md) for a pinned
SOLIDWORKS 2026 snapshot. All new code runs under
`re/automation/InferenceGrid/Authoring`. Keep captured content, local
settings and receipts outside the repository.

## Running

Start from the reviewed supervisor settings described in the linked guide.
Use separate output directories and pin the runner and SDK for each new
worker. Pass each script its guard-side configuration path as the first
argument with the configured Python interpreter and `-B`.

| Worker | Script | Scope and settings |
| --- | --- | --- |
| diameter | LearningPass.py | Set `recipes` to `["hole-simple"]`. Use Learning.json and Learning.sqlite3 under output and the epoch as receipts. |
| precision | RecoverLengths.py | Use Progress.json, Owner.sqlite3 and receipts under the epoch's Recovery directory. |
| arcs | AdvanceChallenges.py | Set `prior_challenges` to the verified fractional Challenges folder. Use a fresh output's Challenges folder for progress, lock and receipts. |
| dimensions | DimensionPass.py | Use Progress.json, Owner.sqlite3 and receipts inside the epoch. |

Copy the existing worker entries into DefaultResearch.json, add these
workers and set `registry` to true. Use a separate supervisor output.
During a handover set each inherited worker's `predecessor` to its
previous supervisor lock. The new supervisor reads progress while the
previous owner is live. It takes over recovery when that lock is released.
PrepareResearchSupervisor.py recognizes the previous deployed launcher
by hash. Use the existing stop, staging, rollback and drained handover
procedure. The live view is Dashboard.html in the new supervisor output.

Run `python -B ResearchRules.py GUARD/DefaultResearch.json RECIPE FILE BUILD`
from the pinned supervisor checkout. Rules.json exposes measured research
projections for move, scale, hole diameter and successful length recovery.
The command checks the registry again after invoking the pinned worker.
Unavailable rules, withdrawn measurements, changed settings, unsupported
builds and a stop marker block reads. Advice remains disabled on the new
workers. This mechanism cannot release SDK code or approve a conversion.

## Experiment selection and evidence

- The original controls left all three angular fields at or below pi.
  The generator rechecks prior native outcomes and adds half a turn to
  one angle at a time. It skips tested directions and totals at or above
  340 degrees. Each independent gain funds one successor. A refusal stops
  the sequence. No held extrusion or legacy capture is resubmitted.
- The SketchHole diameter belongs to a circular driving operand on the
  selected sketch. Runner d6bd1f2b6 learned from one case and checked 80
  additional files across 16 cases, including blind and through-all holes.
  Changing one repeated copy was rejected. The projection returned
  0.0072878 m on an independent through-all save and refused a wrong build.
- The length worker learns copy separation from varying, already resolved
  dimensions in the failed case. It requires a unique owned native scalar,
  display agreement, two copies and a failed wrong-spacing control. It
  withholds publication until every retained case passes. The original
  withdrawal remains in place.
- Runner de52d8afa checks named driving lengths against independently
  reopened system values across P01 through P04. Early runs covered all
  four groups. Counts exclude derived equations. Only observed lengths
  are assessed. These checks do not prove full sketch relationships,
  operation semantics, or native conversion acceptance.

The mirror corpus holds the same plane throughout. Up-to extrusion
changes a plane's location without switching target identity. Resolving
these references requires independently varied targets. They remain open.

## Live handover

Runner dea43069f verified 7 midplane and 8 saves for each of the two
directional experiments, 23 in total, on independent fresh-process reads.
Runner d6bd1f2b6 checked 580 files in 58 offset-start cases. One missing
scalar was recovered. ResearchRules.py returned 0.0011875 m for the
original refusal and rejected a different application build.
After a staged stop and rejection of altered settings the default launcher
started the new supervisor. All five claim files and the three pairs of
new reports and outcomes retained their timestamps. The first 251 files
in the dimension pass yielded 865 comparisons with no holds at that point.
The pass continues independently. No runtime advice request was recorded.

See [automatic resolution](AutomaticResolution.md) for depth recovery,
switch inference, controlled experiments and replay of paired angles.
