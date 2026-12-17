# SOLIDWORKS drawing document demonstrator

The research capture helper can create and measure a drawing with one sheet and three independently placed model views. It takes an already resolved, pinned absolute model path from the caller, applies sheet settings and view positions, and reads the actual sheet properties, view orientations, display modes and referenced-file hashes. The caller owns template creation, pin validation, saving, reopening, edits and restoration.

The implementation accepts the bounded drawing program in `RecipeProgram.py` and refuses unsupported sheet, view, visibility and reference states. It has not been run against SOLIDWORKS, so creation, edits, persistence and vendor acceptance remain unverified. A compile-only check of the capture sources against the installed SOLIDWORKS interop succeeded on 2026-12-17. No vendor application was launched for that check.
