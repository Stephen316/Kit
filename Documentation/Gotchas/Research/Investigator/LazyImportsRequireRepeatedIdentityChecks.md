# Lazy imports require repeated executor identity checks

Expected: checking the controller checkout at startup pins all later tooling execution.

Observed: later actions can import controller modules lazily.
An external source edit after startup could otherwise execute different code under the recorded revision.

Check controller and native roots before every new model reservation and context.
Check both roots again before each real tool action and action intent.
Reject drift as an executor failure, rather than a recoverable model-tool error.
Keep isolated proposal edits outside those trusted roots.

The process regression edits tracked controller source after the first decision.
It rejects the next tool action and every subsequent reservation while that source remains dirty.
