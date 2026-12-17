# Review of baseview.draft.json (reviewer report recorded by coordinator)
Verdict: 0 ok, 7 needs_fix; 7 P1, 10 P2.
- All seven recipes omit an explicit offline conversion step and a target-output edit/rebuild cycle.
- Saved/reopened observations lack numeric tolerances. Provisional: +/-0.01 mm lengths and positions, +/-0.01 deg orientation, +/-0.000001 scale; calibrate against healthy controls.
- Standard three view: body selection is unspecified.
- Predefined view: conversion behaviour before and after model binding is unspecified.
- Flat-pattern view: measurements after rotation are missing.
- Draft parses; referenced PRs support the stated tooling overlap only.
