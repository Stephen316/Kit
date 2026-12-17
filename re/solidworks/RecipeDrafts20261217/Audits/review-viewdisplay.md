# Review of viewdisplay.draft.json (reviewer report recorded by coordinator)
Verdict: 0 ok, 9 needs_fix; 9 P1, 33 P2.
- All scopes need an explicit offline conversion step followed by edits to the converted output in the target application.
- Holdouts are extrapolated from examples; choose independent values.
- Observations must be recorded before closing the document, not only after reopen.
- Add numeric tolerances: +/-0.01 mm sheet positions and dimensions; exact counts and categorical states; explicit volume and centre-of-mass tolerances for output acceptance.
- Correct: hidden-line motion assumptions; tangent-edge orientation; model-break definition (distinguish from drawing break view); alignment and view-label driving edits.
- Measured evidence lists are empty; PR 644 remains open.
