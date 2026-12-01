# Workflow summary paths cross a file write boundary

Candidate 7f39bf5ef8b1234ad3e39f80ba298984829cd946 reported py/path-injection
when the classifier opened the GITHUB_STEP_SUMMARY environment value. Emit the
summary to a fixed local artifact and let the workflow forward it through the
native channel. Preserve the classifier exit status when forwarding a failure.
