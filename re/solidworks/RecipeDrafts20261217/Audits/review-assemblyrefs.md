# Review of assemblyrefs.draft.json (reviewer report recorded by coordinator)
Verdict: 0 ok, 7 needs_fix; 14 P1, 16 P2.
- Lifecycle steps lack explicit edits to the converted output in the target application.
- Saved/reopened observations lack numeric tolerances. Provisional: 0.001 mm dimensions and positions, 0.01 mm^3 volume, exact body counts, calibrated against healthy controls.
- Examples vary single factors in isolation; make them distinctive multi-factor cases.
- The proposed `w + 7 mm` driving edit exceeds the stated control range at its upper bound; pick an edit that stays in bounds for every example and the holdout.
- Smart-component driver and the meaning of "derived assembly" remain unresolved; keep them as explicit unresolved questions.
- All evidence.measured lists are empty (acceptable); PR boundary claims were checked and are not native verification.
