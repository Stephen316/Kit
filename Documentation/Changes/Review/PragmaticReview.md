# Apply a practical reviewer confidence rubric

The reviewer distinguishes source coverage from CI and rollout readiness.
Pending CI, merge-queue acceptance or an explicitly unclaimed post-merge rollout does not alone make source coverage incomplete.
A complete bounded change without concrete blocking defects or material unanswered behavior normally scores 4/5.
P3 suggestions remain advisory; 5/5 is not required.

P1 and P2 findings still require evidence and block approval.
A missing source, necessary caller context, unsupported completion claim or material unresolved contract still prevents a reliable assessment.
The model must name the specific missing behavior rather than request generic extra testing.
All mandatory acceptance evidence for the actual claimed scope remains required, including separate CAD obligations.
The publisher still enforces current CI, revision, score, coverage, draft, conflict and deadline gates.

The change applies after the updated prompt reaches the protected default branch.
The current PR continues to use the previously deployed trusted prompt until then.
Prompt validation and CI are separate from a live post-merge model acceptance observation.

Prettier validation passed for the revised prompt and this entry.
The report schema, configured score threshold and publisher gate implementations are unchanged.
Live acceptance of this revised trusted prompt remains pending its deployment.
