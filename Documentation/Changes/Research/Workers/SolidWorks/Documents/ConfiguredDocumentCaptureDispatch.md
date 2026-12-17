# Configured document capture dispatch

The configured SOLIDWORKS capture host dispatches assembly and drawing demonstrators to document helpers. It validates the document case and pinned prerequisites, creates a baseline in the first owned process, and requires a distinct process to reopen, rebuild, edit, restore and remeasure the saved documents. Document edit files use the fixed `edit-<parameter>-changed` suffix. Receipts retain the configured input and its hash, specification hash, document kind, controls and observed readbacks. Part capture keeps its existing path.

Document capture refuses desktop-retained and routine-readback modes. The drawing path resolves the model against a unique pinned prerequisite before authoring; assembly paths are resolved by the assembly helper. These are research capture tools and do not establish native acceptance. Drawing model replacement checks all three referenced instances before and after the edit.

Verification used C# compilation against the installed interop and batch configuration preflight on five synthetic placeholder cases without starting SOLIDWORKS. Document save, reopen, edits, controls and readback have not been exercised in a vendor application.
