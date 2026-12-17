# Independent review brief (shared)

You review ONE draft file: /tmp/recipe-drafts/<family>.draft.json. Do NOT edit it.
Read /tmp/recipe-context/BRIEF.md (the drafting rules), /tmp/kit-upstream/Documentation/Reference/Operations/CadSuccessCriteria.md and /tmp/kit-upstream/re/Playbook/GenerativeCorpus.md first.

For every scope entry check:
- each evidence.measured item really says what is claimed at the cited file/section (open it in /tmp/kit-upstream);
- no SOLIDWORKS API member names that are uncited;
- controls have units and bounds;
- three examples are genuinely distinct;
- the holdout is independent (not equal to, nor a midpoint or linear extrapolation of, example values; a repeated enum value is acceptable only if the control has too few values and another control is unseen);
- the invalid case truly violates a stated bound, and expected_refusal is observable and distinguishable from a healthy control;
- saved/reopened observations are observable and have a quantity, unit and numeric tolerance;
- driving_edit / recompute / restore are ordered, target the converted output in the target application, and are checkable (before/after/restored values);
- nothing proposed is presented as verified; PR-state claims are supported.
Also propose measurement_definitions (quantity, unit, tolerance) where the draft is vague.

You ARE permitted to write exactly one file: /tmp/swarm-out/review-<family>.json with shape
{"_meta":{"family","reviewed_file","inspected_revision":"218701b09e38ac8832d59273a0183dc17b3a5c55","reviewer"},
 "<scope id>": {"verdict":"ok|needs_fix","findings":[{"field","severity":"P1|P2|P3","issue","suggested_fix"}],"measurement_definitions":[...]}}
Keys must be exactly the draft's scope IDs plus _meta. Validate with `jq -e .`. Inline interpreter heredocs are blocked; use the Write tool.
Final message: counts of ok/needs_fix, P1/P2/P3 counts, top issues.
