# Project evidence text can reject an append

An existing project text field can remain readable but reject a longer replacement.
GitHub returned `Column value must be a valid value for text column` when this task appended delivery evidence.
The failed mutation preserved the previous value.

Keep the existing evidence intact.
Use an available evidence field for a concise delivery link, revision and verification result.
Read back the updated field and native status before reporting synchronization.
Do not interpret the rejected append as a successful project update.

The switch challenge delivery used the available `Feature progress` field after the `Verification evidence` append failed.
The original evidence, assignee, native owner and In Progress status remained intact.
