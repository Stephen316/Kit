import math
import random
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "ApplicationWorkers")]

from NativeAcceptance.Records import FileHash, ReadJson, WriteJson
from NativeAcceptance.SolidWorksBrep import MeasureBrep
from NativeAcceptance.SolidWorksCom import Member
from NativeAcceptance.SolidWorksSemantics import MeasureSemantics
from SolidWorksAvailability import HoldMutex, IsSolidWorksRunning, OracleMutex


# swFileLoadWarning_e identifies document sharing contention in OpenDoc6.
SharingViolationWarning = 4
RepairRequiredError = 2097152


class NativeSharingViolation(ValueError):
    def __init__(self, source, load_errors, load_warnings):
        super().__init__(
            f"SOLIDWORKS OpenDoc6 sharing violation for {source} (load errors={load_errors}, warnings={load_warnings})"
        )
        self.source = source
        self.load_errors = load_errors
        self.load_warnings = load_warnings


class NativeDesktopLoadFailure(ValueError):
    def __init__(self, request, load_errors, load_warnings):
        self.request = {
            "source": request["source"], "source_sha256": request["source_sha256"],
            "configuration": request.get("configuration"), "load_errors": load_errors,
            "load_warnings": load_warnings,
        }
        super().__init__(f"SOLIDWORKS OpenDoc6 rejected the desktop verification input: {self.request}")


class NativeDesktopReopenFailure(NativeDesktopLoadFailure):
    pass


class NativeCleanReopenFailure(NativeDesktopReopenFailure):
    pass


def MeasurePart(document, app):
    import pythoncom
    from win32com.client import VARIANT

    features, parameters, sketches, native_features = [], [], [], []
    feature = Member(document, "FirstFeature")
    while feature is not None:
        if len(features) >= 4096:
            raise ValueError("native feature inventory exceeds 4096 nodes")
        name = str(feature.Name)
        native_features.append(feature)
        warning = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BOOL, False)
        error = feature.GetErrorCode2(warning)
        features.append({"name": name, "type": Member(feature, "GetTypeName2"), "suppressed": bool(Member(feature, "IsSuppressed")), "health": int(error), "message": "warning" if error and warning.value else "error" if error else ""})
        display = Member(feature, "GetFirstDisplayDimension")
        count = 0
        while display is not None:
            count += 1
            if count > 256:
                raise ValueError("native feature dimensions exceed 256 entries")
            dimension = display.GetDimension2(0)
            kind = int(display.Type2)
            unit = "rad" if kind in (3, 16) else "m"
            if str(dimension.FullName).split("@")[1:2] == [name]:
                parameters.append({"name": "@".join(str(dimension.FullName).split("@")[:2]), "value": float(dimension.SystemValue), "unit": unit, "driving": int(dimension.DrivenState) == 2, "dimension_type": kind})
            display = feature.GetNextDisplayDimension(display)
        if Member(feature, "GetTypeName2") in ("ProfileFeature", "3DProfileFeature"):
            sketch = Member(feature, "GetSpecificFeature2")
            segments = Member(sketch, "GetSketchSegments") or ()
            relations = sketch.RelationManager.GetRelations(0) or ()
            sketches.append({"name": name, "entities": len(segments), "constraints": len(relations), "dimensions": count})
        feature = Member(feature, "GetNextFeature")
    semantics = MeasureSemantics(app, document, native_features)
    bodies = []
    for index, body in enumerate(document.GetBodies2(0, False) or ()):
        props = body.GetMassProperties(1.0)
        if props is None or len(props) < 6:
            raise ValueError("native body has no measured mass properties")
        bodies.append({"name": body.Name, "volume_mm3": float(props[3]) * 1e9, "center_mm": [float(item) * 1000 for item in props[:3]], "faces": int(Member(body, "GetFaceCount")), "edges": int(Member(body, "GetEdgeCount")), "vertices": len(Member(body, "GetVertices") or ()), "geometry": MeasureBrep(body, f"body:{index}", semantics["gaps"], document.Extension)})
    return {"bodies": bodies, "features": features, "parameters": parameters, "sketches": sketches, "semantics": semantics, "configuration": str(document.ConfigurationManager.ActiveConfiguration.Name)}


def MeasureSource(app, work, request, *, retain_document=False, edit_prefix="edit-", save_campaign=None, fresh_reopen=False):
    import pythoncom
    from win32com.client import VARIANT

    errors = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    warnings = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    document = app.OpenDoc6(str(work / request["source"]), 1, 3, request.get("configuration") or "", errors, warnings)
    sharing_violation = retain_document and int(warnings.value) & SharingViolationWarning
    result = {"application": "solidworks", "build": str(Member(app, "RevisionNumber")), "load_errors": [int(errors.value)] if errors.value else [], "load_warnings": [int(warnings.value)] if warnings.value else [], "edits": []}
    if retain_document and int(errors.value) & RepairRequiredError:
        failure = NativeDesktopReopenFailure if fresh_reopen else NativeDesktopLoadFailure
        raise failure(request, int(errors.value), int(warnings.value))
    if document is None:
        if sharing_violation:
            raise NativeSharingViolation(request["source"], int(errors.value), int(warnings.value))
        if retain_document and fresh_reopen and request["role"] == "control":
            failure = NativeCleanReopenFailure if errors.value == warnings.value == 0 else NativeDesktopReopenFailure
            raise failure(request, int(errors.value), int(warnings.value))
        if retain_document and request["role"] == "candidate" and (errors.value or warnings.value):
            raise NativeDesktopLoadFailure(request, int(errors.value), int(warnings.value))
        raise ValueError(f"SOLIDWORKS could not open the candidate: {errors.value}")
    try:
        if (retain_document or request["role"] == "capture_sample") and Path(Member(document, "GetPathName")).resolve() != (work / request["source"]).resolve():
            raise ValueError("owned batch opened a different document")
        if sharing_violation:
            raise NativeSharingViolation(request["source"], int(errors.value), int(warnings.value))
        result["opened"] = MeasurePart(document, app)
        if errors.value or warnings.value & ~2 or not document.ForceRebuild3(False):
            raise ValueError(f"SOLIDWORKS load or rebuild failed (load errors={int(errors.value)}, warnings={int(warnings.value)})")
        result["rebuilt"] = MeasurePart(document, app)
        if any(item["health"] for item in result["rebuilt"]["features"]):
            raise ValueError("SOLIDWORKS feature tree contains a rebuild error or warning")
        if request["role"] in ("candidate", "capture_sample"):
            export_data = VARIANT(pythoncom.VT_DISPATCH, None)
            parameters = {item["name"]: item for item in result["rebuilt"]["parameters"]}
            driving = {item["name"] for item in result["rebuilt"]["semantics"]["parameters"] if item["role"] == "driving"}
            independent = [item for item in parameters.values() if item["driving"] and item["name"] in driving]
            factor = 1.1
            if request["role"] == "capture_sample":
                if any(gap.startswith("equations:") for gap in result["rebuilt"]["semantics"]["gaps"]):
                    raise ValueError("unresolved equations prevent safe driving-dimension selection")
                eligible = sorted((item for item in independent if item["unit"] == "m" and item["dimension_type"] == 2 and item["value"] > 1e-9), key=lambda item: item["name"])
                if not eligible:
                    raise ValueError("no supported positive linear driving dimension")
                rng = random.Random(request["sample_seed"])
                independent = [rng.choice(eligible)]
                factor = rng.choice((0.95, 0.98, 1.02, 1.05))
                result["selection"] = {"seed": request["sample_seed"], "eligible": [item["name"] for item in eligible], "factor": factor, "parameter": independent[0]["name"]}
                WriteJson(work / "selection.json", result["selection"])
            if not independent or len(independent) > 16:
                raise ValueError("candidate needs between one and sixteen independent driving parameters for this verification batch")
            for index, parameter in enumerate(independent):
                handle = document.Parameter(parameter["name"])
                original = float(handle.SystemValue)
                value = original * factor if abs(original) > 1e-12 else (0.1 if parameter["unit"] == "rad" else 0.001)
                edit_failure = None
                try:
                    handle.SystemValue = value
                    if not document.ForceRebuild3(False) or not math.isclose(float(handle.SystemValue), value, rel_tol=1e-9, abs_tol=1e-12):
                        raise ValueError("SOLIDWORKS driving edit was not applied or did not rebuild")
                    measured = MeasurePart(document, app)
                    saved = work / f"{edit_prefix}{index}.SLDPRT"
                    save_status = None
                    if save_campaign is not None:
                        from EncoderRoundTrip.DesktopAuthorLock import save_desktop_edit

                        save_status = save_desktop_edit(document, saved, save_campaign)
                    elif not document.Extension.SaveAs(str(saved), 0, 1, export_data, errors, warnings) or errors.value or warnings.value:
                        raise ValueError("SOLIDWORKS could not save the edited candidate without warnings")
                    if sum(path.stat().st_size for path in work.glob(f"{edit_prefix}*.SLDPRT")) > 256 * 1024 * 1024:
                        raise ValueError("edited native output exceeds 256 MiB")
                    result["edits"].append({"parameter": parameter["name"], "original_value": original, "edited_value": value, "unit": parameter["unit"], "measured": measured, "saved": saved.name})
                    if save_status is not None:
                        result["edits"][-1]["save_status"] = save_status
                except Exception as error:
                    edit_failure = error
                    raise
                finally:
                    try:
                        handle.SystemValue = original
                        if not document.ForceRebuild3(False):
                            raise ValueError("SOLIDWORKS driving parameter restore did not rebuild")
                    except Exception as restore_error:
                        if save_campaign is None or edit_failure is None:
                            raise
                        edit_failure.restore_failure = {
                            "type": type(restore_error).__name__,
                            "error": str(restore_error), "hresult": getattr(restore_error, "hresult", None),
                        }
                        edit_failure.add_note(f"Parameter restore also failed: {restore_error}")
                result["edits"][-1]["restored"] = MeasurePart(document, app)
        return {**result, "status": "measured"}
    finally:
        if not retain_document:
            app.QuitDoc(str(Member(document, "GetTitle")))


def MainMeasure():
    import pythoncom
    import win32api
    import win32event
    from win32com.client import DispatchEx

    work = Path(sys.argv[1]).resolve(strict=True)
    request = ReadJson(work / "request.json")
    result = {"status": "unavailable", "nonce": request["nonce"], "source_sha256": request["source_sha256"]}
    app, handle = None, None
    with HoldMutex(OracleMutex) as held:
        if not held or IsSolidWorksRunning():
            WriteJson(work / "response.json", {**result, "error": "close SOLIDWORKS before verification so Kit can start a fresh owned session"})
            return 4
        pythoncom.CoInitialize()
        try:
            if FileHash(work / request["source"]) != request["source_sha256"]:
                raise ValueError("native candidate changed before measurement")
            app = DispatchEx("SldWorks.Application")
            pid = int(Member(app, "GetProcessID"))
            handle = win32api.OpenProcess(0x100000, False, pid)
            if Member(app, "GetDocumentCount"):
                app = None
                raise ValueError("new SOLIDWORKS process unexpectedly contains documents")
            if request["role"] == "capture_sample":
                from WindowsIdentity import process_start

                result.update(pid=pid, process_start=process_start(pid), documents_before=0)
                if not result["process_start"]:
                    raise ValueError("verification process identity unavailable")
            app.UserControlBackground = True
            app.Visible = False
            result.update(MeasureSource(app, work, request), pid=pid)
            if Member(app, "GetDocumentCount"):
                raise ValueError("SOLIDWORKS retained a document after candidate cleanup")
            result["documents_after"] = 0
        except Exception as error:
            result.update(status="failed", error=f"{type(error).__name__}: {error}"[:2048])
        finally:
            if app is not None:
                if not Member(app, "GetDocumentCount"):
                    Member(app, "ExitApp")
                    del app
                    if win32event.WaitForSingleObject(handle, 30000) != win32event.WAIT_OBJECT_0:
                        result.update(status="failed", error="owned SOLIDWORKS process did not exit")
                else:
                    result.update(status="failed", error="SOLIDWORKS retained documents; session left open for recovery")
            if handle is not None:
                handle.Close()
            pythoncom.CoUninitialize()
    WriteJson(work / "response.json", result)
    return 0 if result["status"] == "measured" else 4


if __name__ == "__main__":
    sys.exit(MainMeasure())
