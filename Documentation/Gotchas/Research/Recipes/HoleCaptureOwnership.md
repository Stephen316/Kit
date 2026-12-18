# Capture charge and application ownership

A durable charge reserves a call but ends its SQLite transaction before native execution. Reacquire the common owner and check the outstanding charge before launching the batch. Keep that owner until the report is persisted. An interrupted charge requires recovery and must never be treated as an unused call.
