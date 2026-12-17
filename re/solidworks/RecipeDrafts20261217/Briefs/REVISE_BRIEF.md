# Revision brief (shared)

Revise ONE draft: /tmp/recipe-drafts/<family>.draft.json using its independent review /tmp/swarm-out/review-<family>.json (or /tmp/swarm-out/review-<family>.md if the JSON does not exist; the .md is the reviewer's summary, so also re-check every scope yourself against the REVIEW_BRIEF.md checklist in /tmp/recipe-context/).
First read /tmp/recipe-context/BRIEF.md (drafting rules), /tmp/kit-upstream/Documentation/Reference/Operations/CadSuccessCriteria.md and /tmp/kit-upstream/re/Playbook/GenerativeCorpus.md.

You ARE permitted to write exactly: /tmp/recipe-drafts/history/<family>.draft.v1.json (copy of the original, made BEFORE editing; mkdir -p) and /tmp/recipe-drafts/<family>.draft.json.

Address every P1 and P2 finding; apply P3 where cheap. Typical fixes: replace extrapolated or repeated holdouts with independently reserved values; add measurement definitions (quantity, unit, numeric tolerance) to saved/reopened observations; make driving_edit/recompute/restore ordered steps on the converted output in the target application with before/after/restored values; give invalid cases an executable fixture description and an observable refusal distinct from a healthy control; re-open every cited file for measured claims and correct or move unsupported ones to proposed; remove uncited API member names.

Facts to record in _meta.notes (replace any older wording): catalogue file is byte-identical at assignment revision 24c199271b374723ea1ac8c442b90b725a9340ca and inspected revision 218701b09e38ac8832d59273a0183dc17b3a5c55, sha256 4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1; the assignment's quoted digest 05dec6e1bb0fd57097ed8fb051831a7989c2b5d891ea833e212cbdf85dadf83a does not match the file bytes (unresolved).

Keep status unverified, keep every existing field, exact same scope keys plus _meta. Add _meta.revision_log: per scope, findings addressed and any rejected with reasons.
Validate with jq: object; keys unchanged; every scope has name, prerequisites, setup, controls, examples, holdout, invalid, expected_refusal, saved_observations, reopened_observations, driving_edit, recompute, restore, evidence, unresolved_questions.
Inline interpreter heredocs are blocked; use the Write tool. Do not commit or push.
Final message: findings addressed vs rejected counts.
