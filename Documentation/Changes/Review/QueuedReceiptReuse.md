# Preserve queued review receipt reuse

The serialized review job reloads its original comment with `PollMentions.py --queued`.
It still rejects deleted or edited comments and checks current collaborator permission.
An existing receipt does not reject this queued reload: the runtime selector rechecks the current head and emits `run=false`, preserving the workflow's reused outcome without restoring account credentials or running a model.
Initial admission retains its duplicate-receipt refusal.

Ten actual polling-process cases cover both modes, including all rejection paths.
The queued handled case also executes the production runtime selector and requires `run=false`.
The transport is recorded; these cases do not establish live GitHub acceptance.
Current-head CI, native approval and merge-queue acceptance remain separate requirements.
