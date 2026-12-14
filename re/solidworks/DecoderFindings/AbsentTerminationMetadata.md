# Absent termination metadata

Confidence: confirmed projection defect; no new native format rule is claimed.

Hash-verified public decode cache entries from the four preserved chamfer cases contain sixteen `native:None` values at RecipeFeature attributes/end_condition.
Their termination_code is null. The correctly typed SeedFeature extrusion end is blind.
Core/Adapter.OperationAttrs calls ReadEndMode for every operation with length_mm, including chamfer distance. ReadEndMode(None) makes the string native:None.
This string is a Python absence marker, not a stored native enum value. ReaderEvidence then classifies that invented string as uninterpreted native code.
The active PR476 LengthAttrs module repeats this applicability error. No source changes have been applied there.

The bounded repair retains absent raw termination_code and all existing metadata, and omits only an inapplicable end_condition for chamfers with no code.
Required extrusion absence and every actual unknown code must remain unresolved.
Real retained-archive before-after and independent feature-family controls are required before the repair is proven.
No native oracle or new vendor field inference is authorized in this task.

The first real archive comparison completed both SDK passes but correctly refused exact equality because the derived semantic fingerprint changed.
Only the intended metadata path and solidworks_source_semantic_sha256 differed. The next verification recomputes that typed digest through SemanticShaTwo and CadDocument JSON readback for original, repaired expectation and actual candidate.
No fingerprint is stripped or ignored. Original failed-run outputs remain at the recorded private proof location.

The final guard is narrowed to chamfer only, because other operation families may have required but unread termination semantics. All absent termination contexts outside chamfer retain their prior evidence.

## Remaining native semantic disagreement

Confidence: confirmed disagreement; stored format rule not found.

The sixteen preserved chamfer API witnesses report type 1, equal_distance false and measured angle_rad, while the existing SDK produces equal_distance mode with no angle.
The captured measurements and SDK documents remain unchanged by this bounded metadata repair. Removing a manufactured diagnostic does not establish chamfer intent or geometry correctness.
Next: trace chamfer serializer type/mode and angle-distance field ownership against the recorded binary build and controlled source spans, without fitting values from these four cases.
