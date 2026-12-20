# A receipt can coexist with an outstanding charge

A file in the role directory once prevented orphan handling even when
the writer had exited before updating the allowance database. Repeated
drains could leave scalar projection held indefinitely. File existence
does not identify the charged attempt.

Keep the allowance database with the original receipts. Restart the
supervised owner so it can verify the precommitted digest and charge
identity. Never infer a successful settlement from a matching filename.
Unbound historical receipts require independent reconciliation.
