# Directional expansion request canonicalization

This is a request/projection contract finding, not a newly qualified native format rule. `ProjectMaterial.ReadSteps` omits directional fields exactly equal to their main field. The research emitter fills material directional fields from the validated mechanics. Retaining a redundant explicit override in that validated model caused strict projected equality to fail even though the generated value agreed with the request.

`MaterialRequest.mechanic_spec` now validates all requested directional numbers and retains only values unequal to the parsed base expansion. The raw JSON request is preserved and hashed unchanged; `PrepareRequest.py` emits canonical material semantics. Unequal directional values keep their declared direction and magnitude.

The actual source-unavailable CLI generation case with X expansion equal to base `1e-5` reproduced the refusal before the repair. All seven material process cases passed in 40.19 seconds at `a20c408051b576598688ae7eeaeefa375605cbe4`, covering single, mixed and all-five-direction equality, existing material families and rejection cases. This evidence establishes offline request compatibility only. Native Fusion load, rebuild, edit, save and reopen acceptance remain unmeasured.
