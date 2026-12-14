# COM Name failure can accompany a native heap exit

Expected: a missing COM property raises a normal API error, while a native crash is detected while the worker is running.

Actual: batch 5 produced `AttributeError: <unknown>.Name` before measurement completed. The worker finished before the parent observed the application exit, then cleanup recorded an unforced exit -1073740940 and a secondary AccessDenied termination error. Microsoft identifies [0xC0000374 as STATUS_HEAP_CORRUPTION](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-erref/596a1078-e883-4972-9bbc-49e60bebca55). The text alone does not establish an unsupported Name property or a particular failing source.

Classify only after confirmed owned-process cleanup. Retry the witnessed error only with its attached, unforced fatal exit, within the original attempt budget and backoff. Preserve every failed session and remeasure the complete group with fresh ownership and controls. Never skip the feature, blanket-retry AttributeError, or treat partial measurement as passed.
