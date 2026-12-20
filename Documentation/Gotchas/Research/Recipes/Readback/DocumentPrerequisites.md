# Document descriptors lack part operations

The part insert check looked up `operation` before document dispatch, so
even valid assembly requests failed before dependency planning. Dispatch
on `document_kind` first. Do not invent a part operation for a document.

Even a verified receipt can point to a baseline that later becomes unavailable.
A missing file used to abort the batch before the planner could select
independent documents. Hold the unavailable source and its dependents.
Do not replace a missing file with another save of the same model.
