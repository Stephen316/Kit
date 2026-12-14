# Batch result delays already sealed groups

A verified desktop group can finish while other groups in its native batch still require authoring or reopen. The original decode job depends on the completed batch result, so the decoder can't claim that case yet.

Use the progressive checkpoint intake when the group receipt already exists and its source, batch execution, independent reopen controls and archive hashes pass validation. It creates a separate decoder input without altering the batch's job or dependencies. Keep the report and its catalogue descriptor together for later investigation.

See [progressive checkpoint evidence](../../../../Changes/Research/Investigator/ProgressiveCheckpointEvidence.md).
