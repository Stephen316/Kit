# Fusion reader integration with accepted main

PR #397 integrates accepted main `948436f2aa440e18642270d7c9935efb7c2af7a1` into previous head `908ce3b994f980491f8264bf15a351d4d6ca7e42`. Only generated planning views conflicted. The source registers and both delivery histories remain intact, and the existing generator rebuilds the views.

The automatic CLI merge retains the exact SOLIDWORKS writer-class qualification used by #397 and the format-specific measurement receipt dispatch from main. Fusion measurements still use their own receipt key. Existing source custody, refusal and publication checks remain enabled.

All 105 selected real-process cases passed in 103.15 seconds with CPython 3.14.6 and uv 0.12.5. They exercise cold SOLIDWORKS CLI conversion and refusals, Fusion measurement CLI publication, offset SDK/CLI reads, rim SDK/CLI reads and isolated deferred imports. The executed merged `ConvertFile.py` SHA-256 is `91c07e8be7b8d951541186c732995eadad6e441310f55ed38fe8fd02648e08f4`. An initial run selected the host uv version and failed during offline wheel preparation; the recorded successful run uses the cached CI-pinned uv executable. No process assertions changed.

Fresh current-head CI, configured review and native merge-group acceptance remain required. This merge does not supply new native CAD acceptance or complete the broader writing programme. Organization project synchronization remains unavailable with the current credentials.

The separate #340 → #343 → #345 reader stack remains blocked by excluded #121. Its isolated #340 delta imports four typed body-owner modules absent from main and needs the five-argument `ReadXmtArrayMut` support inherited through #121. Retargeting the existing head would include that excluded ancestry. See the [stack prerequisite gotcha](../../../Gotchas/Conversion/Solidworks/Readers/StackedReaderPrerequisites.md). No reader-stack branch, base, ownership or acceptance claim is changed here.

The combined tree initially had 33 direct files in the promotion change directory. The decoded-promotion overview moves into its focused `Promotion/Decoded` folder, with maintained links and its internal relative links updated. Historical revision-bound evidence paths are retained.

The subsequent integration merges accepted documentation-only main `075bb51f35f79de903add5ec72c8bb2eedb809a0` into head `afab2650a069be42c90fe5611f21219a1412008f`. It retains PR #296's SOLIDWORKS reader/writer plan and PR #397's compatibility-gate records. Only three generated planning views conflict; rebuilding all 19 views from the combined source records resolves them. No executable source, workflow or test changes are introduced by this integration. The preceding head passed all 72 PR checks and the 72-case hosted compatibility gate, with a verified current-head approval. Fresh checks, review and native queue acceptance remain pending for the merged revision.
