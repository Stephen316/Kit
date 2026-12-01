import json as JsonTools
import subprocess as ProcessTools
from pathlib import Path

from Input.MakeContext import MakeContext
from ObjectMap import ObjectMap
from Bundle.PlanBundle import PlanBundle


# full immutable inputs must remain available independently of the initial model prompt capacity
def BuildBundle(
    Evidence: dict[str, object],
    PullData: dict[str, object],
    FileList: list[dict[str, object]],
    Settings: dict[str, object],
    RequestId: int | None,
) -> str:
    Context = MakeContext(
        Evidence, {**PullData, "changed_files": len(FileList)}, Settings, RequestId
    )
    Context["forge_changed_file_count"] = PullData["changed_files"]
    Context["inventory_basis"] = (
        "Complete immutable Git difference without forge file pagination"
    )
    ProofData = PlanBundle(Evidence, Settings, FileList)
    if ProofData is not None:
        Context["generated_verification"] = ProofData
    Request = Path("ReviewInput/BundleRequest.json")
    Request.write_text(
        JsonTools.dumps(
            {
                "Evidence": Evidence,
                "Settings": Settings,
                "FileList": FileList,
                "GeneratedProof": ProofData,
                "Description": Context["body"],
            }
        )
    )
    Result = ProcessTools.run(
        [
            "node",
            str(Path(__file__).with_name("Collect.cjs")),
            str(Request),
            "ReviewInput/Bundle",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=600,
    )
    BundleData = ObjectMap(JsonTools.loads(Result.stdout))
    Context["bundle"] = BundleData
    Context["files"] = BundleData.pop("files")
    if "review_scope" in BundleData:
        Context["review_scope"] = BundleData.pop("review_scope")
        ObjectMap(Context["review_runtime"])["review_mode"] = "adaptive-diff"
        ObjectMap(Context["review_runtime"])["reasoning_effort"] = "low"
        ObjectMap(Context["review_runtime"])["service_tier"] = "default"
    Context["omitted_file_count"] = BundleData["required_unavailable_count"]
    Context["input_complete"] = BundleData["required_unavailable_count"] == 0
    if "review_scope" in Context:
        Context["input_complete"] = (
            bool(Context["input_complete"])
            and bool(BundleData["scope_policy_complete"])
            and bool(BundleData["scope_references_complete"])
            and bool(ObjectMap(ObjectMap(Context["review_scope"])["budget"])["can_run"])
            and not ObjectMap(Context["review_scope"])["material_excluded"]
            and not ObjectMap(Context["review_scope"])["unavailable_diffs"]
            and Evidence["base_sha"] == Evidence["merge_base_sha"]
            and not BundleData["generated_unverified"]
            and (
                bool(ObjectMap(Context["review_scope"])["selected_files"])
                or bool(ObjectMap(Context["review_scope"])["planning_input_files"])
            )
            and bool(ObjectMap(Context["review_scope"])["generated_inputs_complete"])
            and len(
                JsonTools.dumps(Context.get("body") or "", ensure_ascii=False).encode()
            )
            <= 20000
        )
    Context["policy"] = (
        "Read the required policy identities through the restricted source reader before reviewing"
    )
    return JsonTools.dumps(Context)
