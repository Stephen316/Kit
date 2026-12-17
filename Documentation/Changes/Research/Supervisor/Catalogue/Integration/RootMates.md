# Root assembly constraints

SW-AUTO-PIPELINE extends the supervised assembly dependency scan above #697.
Run the existing assembly and part reads together. In Dependencies.json,
published entries report root_constraint_counts after exact ordered comparisons
with the paired documents. Held entries preserve root_constraints, entity_bindings
and paired_path_mates. Only nonempty paths with every occurrence paired count.
Nested streams remain owned by their source documents.

[Replay evidence](../../../../../../re/automation/Acceptance/AssemblyCoverage/RootMates.json)
covers 772 root mates across five publications. The held V8 returned 489 mates
and 1,002 entities twice, with 425 mates backed by paired occurrence paths.
[Missing paths](../../../../../Gotchas/Research/Offline/MissingMatePaths.md)
remain unresolved. Exit 3 preserves the missing source hold. These checks do
not validate geometry selections, solver behavior or conversion.
