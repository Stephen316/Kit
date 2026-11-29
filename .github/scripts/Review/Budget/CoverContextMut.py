from ObjectMap import ObjectMap
from Planning.PlanCoverage import PlanCoverage


# rebuilding proof from remaining raw sources prevents stale generated coverage after a budget omission
def CoverContextMut(
    Context: dict[str, object],
    Evidence: dict[str, object],
    Settings: dict[str, object],
    Sources: list[dict[str, object]],
) -> None:
    Context.pop("generated_verification", None)
    ProofData = PlanCoverage(Evidence, Settings, Sources)
    if ProofData is not None:
        Receipts = ObjectMap(ProofData["files"])
        for Source in Sources:
            FileName = str(Source["path"])
            if FileName in Receipts:
                Identity: dict[str, object] = {
                    FieldKey: Source[FieldKey]
                    for FieldKey in ("path", "status", "previous_path")
                    if FieldKey in Source
                }
                Source.clear()
                Source.update(
                    {
                        **Identity,
                        "verified_generated": Receipts[FileName],
                    }
                )
        Context["generated_verification"] = ProofData
    Context["files"] = Sources
    Context["omitted_file_count"] = int(str(Context["changed_file_count"])) - len(
        Sources
    )
    Context["input_complete"] = Context["omitted_file_count"] == 0 and not any(
        "omitted" in Source for Source in Sources
    )
