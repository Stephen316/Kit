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
    Context["omitted_file_count"] = BundleData["required_unavailable_count"]
    Context["input_complete"] = BundleData["required_unavailable_count"] == 0
    Context["policy"] = (
        "Read the required policy identities through the restricted source reader before reviewing"
    )
    return JsonTools.dumps(Context)
