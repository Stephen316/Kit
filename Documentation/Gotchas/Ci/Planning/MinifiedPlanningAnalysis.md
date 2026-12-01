# Minified board output obscures quality diagnostics

Queue run 46669909756 reports 71 quality warnings against the inherited minified
planning board, including reused identifiers and automatic semicolon insertion.
Keep the checked-in production bundle readable so diagnostics retain stable names
and statements. Regenerate it with the pinned board build and refresh planning
hashes. This changes build output, not scanner rules; remote clearance is pending.
