from hashlib import sha256

from InferenceInputs import read_input, read_json_input
from InferenceGrid.Authoring.NativeReport import ParseNativeReport


def ReadNativeEvidence(SessionPath, PacketValue, Sources):
    Inputs = PacketValue["inputs"]
    if "native.report" not in Inputs:
        return {}
    AcceptedDescriptor = Inputs["native.accepted"]
    ReportDescriptor = Inputs["native.report"]
    BundleDescriptor = Inputs.get("bundle")
    Dependency = AcceptedDescriptor["binding"]["dependency"]
    if (
        BundleDescriptor is None
        or ReportDescriptor["binding"]
        != {"dependency": Dependency, "artifact": "report"}
        or BundleDescriptor["binding"].get("dependency") != Dependency
    ):
        raise ValueError(
            "native evidence must bind the same capture dependency and report"
        )
    Accepted = read_json_input(SessionPath, AcceptedDescriptor)
    Content = read_input(SessionPath, ReportDescriptor, 16 * 1024 * 1024)
    Pin = {"sha256": sha256(Content).hexdigest(), "size_bytes": len(Content)}
    if PacketValue["job"]["options"]["application"] != "solidworks":
        raise ValueError("native report comparison supports SOLIDWORKS captures only")
    return BindNativeEvidence(
        Accepted, AcceptedDescriptor["sha256"], ParseNativeReport(Content), Pin,
        BundleDescriptor["binding"]["artifact"], Sources,
    )


def BindNativeEvidence(Accepted, CaptureDigest, Report, Pin, BundleRole, Sources):
    if Accepted.get("session_version") != 1 or Accepted["result"]["outcome"] != "completed":
        raise ValueError("native evidence requires a completed accepted capture")
    if Accepted["output_artifacts"].get("report") != Pin:
        raise ValueError("native report differs from its accepted artifact")
    Records = Accepted["result"]["records"]
    if Records.get("application") != "solidworks":
        raise ValueError("native report comparison supports SOLIDWORKS captures only")
    if "cases" in Records:
        Cases = [
            Case
            for Case in Records["cases"].values()
            if Case.get("bundle_artifact") == BundleRole
        ]
    else:
        Cases = [Records] if BundleRole == "bundle" else []
    if len(Cases) != 1:
        raise ValueError("native evidence lacks one selected bundle case")
    Case = Cases[0]
    Reports = Report.get("cases", [Report])
    Matches = [Row for Row in Reports if Row.get("case") == Case["case"]]
    if len(Matches) != 1:
        raise ValueError("native report case is missing or ambiguous")
    Selected = Matches[0]
    if Selected.get("application") != "solidworks":
        raise ValueError("native report belongs to another application")
    Mode = Selected.get("verification_mode", "not_recorded")
    AcceptedMode = Case.get("verification_mode")
    if "verification_mode" in Case and AcceptedMode != Mode:
        raise ValueError("native report verification mode differs from accepted case")
    Independent = (
        Case.get("native_verified") is True
        and AcceptedMode == Mode == "fresh_process"
    )
    Archives = Selected["archives"]
    Roster = {
        Row["file"]: {"sha256": Row["sha256"], "size_bytes": Row["size_bytes"]}
        for Row in Archives
    }
    if len(Roster) != len(Archives) or Roster != Case["archives"]:
        raise ValueError("native report archive roster differs from its accepted case")
    if "bundles" in Records and Roster != Records["bundles"][BundleRole]:
        raise ValueError("native report case differs from its selected bundle")
    Observed = Selected["measurements"]["observations"]["reopened_files"]
    if set(Observed) != set(Roster) or set(Sources) != set(Roster):
        raise ValueError("native observation roster differs from the decoded archives")
    Bound = {}
    for Name, Raw in Sources.items():
        SourcePin = {"sha256": sha256(Raw).hexdigest(), "size_bytes": len(Raw)}
        if SourcePin != Roster[Name] or not isinstance(Observed[Name], dict):
            raise ValueError("native observation source identity differs")
        Bound[Name] = {
            "feature_family": Selected["case"].get("options", {}).get("program", {}).get("operation", {}).get("kind", Selected["case"]["recipe"]),
            "source_sha256": SourcePin["sha256"],
            "capture_result_sha256": CaptureDigest,
            "report_sha256": Pin["sha256"],
            "bundle_sha256": Accepted["output_artifacts"][BundleRole]["sha256"],
            "verification_mode": Mode,
            "independent": Independent,
            "observations": Observed[Name],
        }
    return Bound
