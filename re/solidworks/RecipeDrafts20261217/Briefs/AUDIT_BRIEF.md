# Offline audit brief (easy tier, shared by audit workers)

Read-only source: /tmp/kit-upstream (upstream TryUniCAD/Kit main 218701b09e38ac8832d59273a0183dc17b3a5c55). Catalogue:
re/solidworks/PlannerCatalog/Sources/FeaturePlan.json (68 families, 585 subfeatures; sha256 4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1).
Existing recipe spec file: re/automation/FeatureRecipeSpecs.json (guide: Documentation/Changes/Research/Controller/FeatureRecipeSpecs.md).
Live claims: Documentation/Planning/Links.json (ScopeLinks), Documentation/Planning/Generated/{Claims.jsonl,Scopes.jsonl,Tasks.jsonl}.
Open PR context: `gh pr list -R TryUniCAD/Kit --state open` and saved files in /tmp/recipe-context/ (pr644 adds offline recipe discovery; pr200/pr258/pr232/pr236 bounded claims).

Read first, in full: AGENTS.md, Documentation/Reference/Operations/CadSuccessCriteria.md, re/Playbook/README.md (plus Evidence.md and GenerativeCorpus.md).

Rules
- Write ONLY your named output under /tmp/swarm-out/ (scratch allowed under /tmp/swarm-scratch-<task>/). Never edit /tmp/kit-upstream or /tmp/hoplite/workspace, never commit/push/comment/open PRs, no live CAD.
- No vendor code, captured bytes, decompiled listings or private files in output. Do not invent SOLIDWORKS API names; cite file + section for every factual claim. Label anything not directly read as "unverified".
- Inline interpreter heredocs (python - <<EOF) are blocked; use the Write tool for files and jq/rg for analysis. Validate JSON outputs with `jq -e .`.
- Every output JSON gets a top-level "_meta": {task, inspected_revision, catalogue_sha256, method, limitations}.
- Final message: output path(s), headline counts, top findings, and what you could not check.
