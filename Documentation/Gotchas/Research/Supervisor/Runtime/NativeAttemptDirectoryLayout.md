# Capture evidence can live directly beneath a cohort

The previous fallback observer checked only `Catalogue/NativeAttempts` beneath each cohort.
The incident capture cohort stored its attempts directly in `NativeAttempts`.
The observer could therefore miss startup evidence in that layout.

The observer now checks both locations and verifies that evidence paths stay within their attempt root.
The filesystem integration smoke uses the direct layout.
See [the fallback policy change](../../../../Changes/Research/Operations/CaptureHostFallbackLadder.md).
