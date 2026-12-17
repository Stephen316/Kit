# Native process commit caps require their experiment setting

## Expectation

The operator expected each staggered SOLIDWORKS process to have an active private-commit limit.
Setting `desktop_workers` alone does not enable that limit.

## Actual behavior

The pinned catalogue enables experimental commit limits only when `desktop_learned_commit_margin` equals `1.10`.
The capacity tracker also requires enough representative completed samples before it returns a process limit.
Without that setting, `native_commit_limit` returns `None`.
The observed five-worker host omitted the setting.
Its phase receipts recorded `process_commit_limit_bytes: null` and `CommitExperiment.json` recorded `enabled: false`.
Live physical-memory and commit admission checks still ran.
Those checks are distinct from a process commit cap.

## Workaround

Record the actual host setting and phase receipt before claiming that a native process cap is active.
Keep existing safety settings unchanged during a host-count-only rollout.
Treat any experimental cap enablement as a separate configuration change requiring measured acceptance.

See [catalogue capacity](../../../../../re/automation/CaptureTools/Catalogue/SolidWorks/CatalogueCommitCapacity.py)
and [desktop scheduling](../../../../../re/automation/CaptureTools/Catalogue/SolidWorks/DesktopCatalogue.py).
