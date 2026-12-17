# Offline SOLIDWORKS recipe draft brief (shared by all four workers)

## Inputs and boundaries
- Source checkout (READ ONLY, detached): /tmp/kit-upstream at upstream TryUniCAD/Kit main 218701b09e38ac8832d59273a0183dc17b3a5c55.
  The assignment snapshot named revision 24c199271b374723ea1ac8c442b90b725a9340ca and catalogue sha256 05dec6e1...; the live
  re/solidworks/PlannerCatalog/Sources/FeaturePlan.json at 218701b0 has sha256 4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1.
  All 37 IDs still exist there with every stage (authoring/decoding/writing/verification) "unverified". Record both revisions in your output.
- Output: write exactly one file, /tmp/recipe-drafts/<family>.draft.json. Write nothing else anywhere except scratch under /tmp/recipe-scratch-<family>/.
- Do NOT edit /tmp/kit-upstream or /tmp/hoplite/workspace, shared registries, project cards, ledgers, planning files, supervisors, FeatureRecipeSpecs.json. No git commits, pushes, PRs, comments. No live CAD.
- Do not copy vendor code, captured bytes, decompiled listings or private files. Do not invent SOLIDWORKS API names: only name an API member if you find it cited in the checkout (give file + section) — otherwise describe the UI action or write "API member unresolved" in unresolved_questions. Do not claim any test or capture result that you did not read in a checked-in evidence file.
- Inline interpreter heredocs (python - <<EOF) are blocked by workspace policy. Use the Write tool for files and `jq` for validation (e.g. `jq -e 'type=="object"' file`, `jq -r 'keys[]' file`).

## Required reading (in /tmp/kit-upstream), in full
AGENTS.md; .agents/skills/standard-pr-practice/SKILL.md; Documentation/Reference/Operations/CadSuccessCriteria.md; re/Playbook/README.md plus the applicable chapter (GenerativeCorpus.md is the closest for recipe design; also skim Evidence.md). Then search for existing evidence on your scopes: rg -il in re/, Documentation/Reference/Research, Documentation/Gotchas, Documentation/Changes, and the FeatureRecipeSpecs.json file (find it with rg --files | rg FeatureRecipeSpecs) to confirm your families are absent there.

## Live ownership already checked by the coordinator (re-verify anything you rely on)
/tmp/recipe-context/live-scope-links.jsonl (from Documentation/Planning/Links.json):
- sw:family:properties:part-material -> PR260 decode "Assigned part material read subset" (PR260 is CLOSED). Related OPEN PR #232 "read bounded part material visuals" (/tmp/recipe-context/pr232.*).
- sw:family:configuration:configuration -> PR200 decode "Bounded configuration master bridge" (OPEN).
- sw:family:configuration:equation -> PR258 write "Measured width-to-depth equation only" (OPEN, /tmp/recipe-context/pr258.*).
- sw:family:document:part-document -> OfflinePartCorpusReplay decode checking (re/OfflinePartCorpusReplay/README.md), Replay20261204, A08-Retry.
- OPEN PR #644 adds offline recipe discovery tooling (re/automation/InferenceGrid/RecipeDiscovery) but does not author recipes for these families (/tmp/recipe-context/pr644.*). OPEN PR #236 (assemblies write), #619/#626 (property manager / cut-equation readers; they touch these IDs only via regenerated planning boards). Use `gh pr view N -R TryUniCAD/Kit` if you need more.
Rule: these claims cover bounded decode/write subsets, not recipe drafting. Draft the scope (status unverified), cite the claim in evidence, keep your recipe consistent with and not duplicating its boundary, and list the interaction in unresolved_questions. Set status "skipped" with a reason ONLY if you find an existing checked-in or open-PR recipe that already covers that exact scope.

## Output schema
One JSON object keyed by the exact scope IDs of your family (no extra keys, no missing keys, no duplicates) PLUS one extra top-level key "_meta" containing: family, inspected_revision (218701b0...), assignment_revision (24c19927...), catalogue_sha256_live, catalogue_sha256_assignment, generated_by, notes.
Each proposed scope value:
{ "status": "unverified", "name", "prerequisites": [..], "setup": [ordered steps], "controls": [{"name","unit","min","max","default","notes"}],
  "examples": [3 distinctive cases, each {"id","values":{...},"why_distinctive"}], "holdout": {"id","values","why_independent"},
  "invalid": {"id","values","why_invalid"}, "expected_refusal": "observable refusal and how it differs from a healthy control",
  "saved_observations": [..], "reopened_observations": [..], "driving_edit": [ordered steps], "recompute": [ordered steps + observable], "restore": [ordered steps + observable],
  "evidence": {"measured": [{"file","section","claim"}], "proposed": ["clearly proposed, unverified expectations"]},
  "unresolved_questions": [..] }
Skipped scope value: {"status":"skipped","reason":"..."}.
Rules: holdout values must not equal any example value for the same control and must not be an interpolation midpoint trivially derived from examples — say why it is independent. The invalid case must be outside stated bounds or structurally impossible. Observations must be observable (feature tree node, property value, mass, rebuild state, error dialog/diagnostic) and say how failure differs from the control. Every "measured" entry must cite a real file in /tmp/kit-upstream that you read and its heading/section; if none exists, leave measured empty and say so. Everything else goes under proposed. Units and bounds are proposals unless cited.

## Self-check before finishing
1. jq -e 'type=="object"' on the file.
2. jq -r 'keys[]' and compare to your exact ID list plus _meta (count must match).
3. For each scope confirm all 15 fields present for unverified entries.
4. Grep your file for any API identifiers and confirm each is cited or removed.

## Report back (final message)
Output path; counts by status; the source revision; per-scope one-line note of any overlap found; the full list of unresolved questions grouped by scope (short); anything you could not check.

## Note added on relaunch
Earlier partial drafts from a stopped model are in /tmp/recipe-drafts/deepseek-partial/. Ignore them; draft independently from the checkout.
