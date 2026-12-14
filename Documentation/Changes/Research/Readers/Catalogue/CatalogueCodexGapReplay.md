# Group SOLIDWORKS reader gaps for Codex and offline replay

The serial scheduling described below remains available for offline research and saved-result repair. New native catalogue programmes default to [capture-priority scheduling](../../Supervisor/Catalogue/Scheduling/CapturePriorityScheduling.md), which runs eligible native capture independently of repair delays.

The SOLIDWORKS research programme can request a Codex proposal for unresolved rules in saved catalogue cases.
Use `--codex-repair PROFILE` to enable this step.
The profile sets the permitted source modules, approved format guidance, call budget and local qualification image.

The programme groups decoder findings by reason, field and typed record context.
The request contains a bounded summary of a group and the approved source context.
Saved CAD files and captured measurements stay on the research host.
The programme replays each candidate against the group's retained files in an offline qualification container.
It records the result before the next native batch.
On resume, the programme reuses recorded proposals.
Provider errors and an exhausted call budget block the next native batch.
When the saved files refute a candidate, the programme records the result and can continue unrelated pending work.

Use `--repair-saved RESULT` to investigate an earlier capture directly.
Retain the catalogue result and its associated object store.
See the [command procedure](../../../../Tasks/ResearchCommandLine.md#request-codex-repairs-for-saved-solidworks-cases).

The output includes candidate patches and replay evidence for review.
The programme leaves candidate patches in the output directory.
Native verification and qualification still require independent source observations and a measured target-application run.
This change applies to the developer research programme. Production conversion does not call Codex.

## Verification

The installed Codex CLI returned a structured, unchanged source proposal in 6.042 seconds for one synthetic request.
The request contained an invented Python module and no CAD data.
On two retained catalogue cases, offline grouping covered 16 saved archives and found 52 distinct gaps, 49 shared across both cases. The grouping distinguishes native record classes such as reference planes and document folders.
The same two cases produced identical results in 7.788 seconds with an empty grouping cache and 0.357 seconds with the populated cache.
These measurements cover grouping and the provider separately.
End-to-end container replay requires the qualification image. The development desktop had no Docker runtime.
The public saved-only command and its resume returned exit 2 with byte-identical results on two sealed fixture parts. It reported 48 groups blocked on the missing runtime and two requiring independent evidence. It reserved zero Codex calls.
