# Rename identity must survive patch removal

Complete before and after snapshots can replace redundant patch text, but their source entry must also retain the original filename. Previously, the collector used `previous_filename` to read old snapshots without publishing it. Trimming the patch then erased the only visible old pathname while leaving `input_complete` true.

Retain `previous_path` as structured metadata before fitting, including refusal entries. Preserve that identity when replacing generated sources with verified receipts. Assert actual old-path before/target blobs and new-path head blobs through the production context CLI under pressure. Missing or oversized snapshots remain explicitly partial; a retained pathname alone does not establish source coverage. [Behavior and process evidence](../../../Changes/Review/RetainedRenamePaths.md)
