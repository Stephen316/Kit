# SPDX-License-Identifier: MIT
"""Replay measured two-part assemblies using only their controller inputs."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from CaptureTools.Catalogue.SolidWorks.CheckDocumentReads import CheckDocumentReads, Compare
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from InferenceGrid.Authoring.DocumentJobs import RestoreParents
from InferenceGrid.Authoring.ReadNative import ReadNative
from InferenceInputs import parse_metadata, read_input, read_json_input
from Records import digest


def AssemblyInputs(session, packet):
    inputs = packet["inputs"]
    selected = {name: inputs[name] for name in ("native.accepted", "bundle")}
    capture = selected["native.accepted"]["binding"]["dependency"]
    report = inputs["assembly.report"]
    if (selected["bundle"]["binding"] != {"dependency": capture, "artifact": "bundle.0"}
            or report["binding"] != {"dependency": capture, "artifact": "report"}):
        raise ValueError("assembly dependencies disagree")
    accepted = read_json_input(session, selected["native.accepted"])
    receipt = accepted["receipt"]
    records = accepted["result"]["records"]
    execution = records["execution"]
    if (receipt["job_id"] != capture or receipt["kind"] != "capture.catalogue.solidworks.batch"
            or receipt["exit_status"] != 0 or receipt["orphan"] is not False
            or receipt["signal"] is not None or receipt["stop_reason"] is not None
            or execution["tool_version"] != packet["job"]["tool_version"]
            or records["application"] != "solidworks" or records.get("fixture_only")):
        raise ValueError("assembly capture was not accepted at this revision")
    if "native.report" in inputs:
        alias=inputs["native.report"]
        if (alias["binding"]!=report["binding"] or alias["sha256"]!=report["sha256"]
                or read_input(session,alias,64*1024*1024)!=read_input(session,report,64*1024*1024)):
            raise ValueError("assembly report and native report differ")
    parents = {k:v for k,v in inputs.items() if k not in (*selected, "assembly.report","native.report")}
    dependencies = {k:v for k,v in packet["dependencies"].items() if k != capture}
    if execution["input_sha256"] != {k:v["sha256"] for k,v in parents.items()}:
        raise ValueError("decoder inputs differ from the captured dependencies")
    schedule = read_json_input(session, parents["cases"])
    sample, = schedule["samples"]
    case = sample["case"]
    proof = records["cases"][sample["sample"]]
    if (sample["sample"] != "solidworks:" + digest(case)[:16]
            or case.get("document_kind") != "assembly" or proof["case"] != case
            or proof.get("native_verified") is not True or proof["bundle_artifact"] != "bundle.0"
            or proof["verification_mode"] != "fresh_process" or "native_rejection" in proof):
        raise ValueError("assembly has no fresh verification")
    sources = ReadNative(session, {"inputs": selected})
    raw = read_input(session, report, 64 * 1024 * 1024)
    if accepted["output_artifacts"]["report"] != {"sha256": sha256(raw).hexdigest(), "size_bytes": len(raw)}:
        raise ValueError("assembly report changed")
    result, = parse_metadata(raw)["cases"]
    if result["case"] != case or result["verification_mode"] != "fresh_process":
        raise ValueError("assembly report identifies another capture")
    restored = RestoreParents(session, dict(packet, inputs=parents, dependencies=dependencies),
                              [sample], records["source_pins"])
    measured = result["measurements"]
    configured = ValidateSolid(measured["configured_case"])
    references, by_hash = [], {}
    for dep in case["prerequisites"]:
        item = restored[dep["recipe"], dep["case"]]
        pin, path = item["sha256"], item["path"]
        if pin in by_hash:
            raise ValueError("ambiguous component identity")
        by_hash[pin] = path
        references.append(dict(dep, file=f"Prerequisites/{pin}/{path.name}", sha256=pin))
    if digest(configured) != digest(dict(case, prerequisites=references)):
        raise ValueError("assembly configuration differs from restored prerequisites")
    observed = measured["observations"]
    if CheckDocumentReads(configured, observed) != set(sources):
        raise ValueError("assembly archive roster differs from reopened measurements")
    return sources, by_hash, observed["reopened_files"]


def LinkedDocument(content, files, components):
    from convert.adapters.base import ReadOptions
    from convert.adapters.solidworks.Core.Adapter import SldprtAdapter, SemanticShaTwo, KSourceSemanticShaTwoFive
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Format import KitDocStream
    from interchange.Core.Common import FreezeMapping

    def qualify(doc):
        doc = replace(doc, metadata=FreezeMapping({**doc.metadata, "kit.research_read_status":"unqualified"}))
        return replace(doc, metadata=FreezeMapping({**doc.metadata, KSourceSemanticShaTwoFive:SemanticShaTwo(doc)}))

    if SldprtArchive.from_bytes(content).get(KitDocStream) is not None:
        raise ValueError("embedded document is not a native assembly")
    expected = {row["sha256"]: row for row in components}
    if len(expected) != 2 or len(components) != 2 or not expected.keys() <= files.keys():
        raise ValueError("expected two distinct pinned component sources")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        labels, names = {}, set()
        for pin in sorted(expected):
            path = files[pin]
            if (not path.is_file() or path.is_symlink() or path.name.casefold() in names
                    or path.resolve(strict=True) != path or path.suffix.casefold() != ".sldprt"):
                raise ValueError("ambiguous component location")
            names.add(path.name.casefold())
            data = path.read_bytes()
            if sha256(data).hexdigest() != pin or SldprtArchive.from_bytes(data).get(KitDocStream) is not None:
                raise ValueError("changed or embedded assembly part")
            target = folder / path.name
            with target.open("xb") as output:
                output.write(data)
            labels[pin] = (str(target), f"Prerequisites/{pin}/{path.name}")
        doc = SldprtAdapter().read(content, ReadOptions(strict=True, include_brep=False,
            include_tessellation=False, values={"component_search_root": str(folder),
            "resolve_components":True,"discover_companions":False}))
        for pin, (name, _) in labels.items():
            path = Path(name)
            if path.is_symlink() or path.resolve(strict=True) != path or sha256(path.read_bytes()).hexdigest() != pin:
                raise ValueError("component changed during decoding")
        graph = doc.assembly
        if graph is None or len(graph.documents) != 2:
            raise ValueError("assembly did not resolve both component documents")
        children = {}
        for item in graph.documents:
            child = item.document
            pin = child.source.sha256
            if (pin not in labels or child.source.path != labels[pin][0]
                    or child.source.format_id != "solidworks.sldprt"):
                raise ValueError("unbound assembly component")
            child = qualify(replace(child, source=replace(child.source, path=labels[pin][1])))
            children[item.id] = replace(item, document=child)
        definitions, linked = [], {}
        for definition in graph.definitions:
            if definition.id != graph.root_definition_id:
                if definition.document_id not in children:
                    raise ValueError("missing assembly definition")
                part = children[definition.document_id].document
                pin = part.source.sha256
                if (definition.source_sha256 != pin or definition.source_path != labels[pin][0]
                        or definition.source_format_id != part.source.format_id
                        or definition.configuration_name != expected[pin]["configuration"]
                        or (definition.configuration_name and not any(
                            c.active and c.name == definition.configuration_name for c in part.configurations))):
                    raise ValueError("unresolved component identity or configuration")
                linked[definition.id] = pin
                definition = replace(definition,source_path=labels[pin][1])
            definitions.append(definition)
        seen = set()
        for instance in graph.instances:
            if instance.suppressed or instance.owner_definition_id != graph.root_definition_id or instance.definition_id not in linked:
                raise ValueError("unexpected nested component")
            pin = linked[instance.definition_id]
            if instance.configuration_name != expected[pin]["configuration"]:
                raise ValueError("assembly instance configuration differs from native readback")
            matrix = instance.transform.values
            Compare([matrix[i] for i in (0,1,2,4,5,6,8,9,10)], expected[pin]["rotation"], "component basis")
            Compare(list(matrix[12:]), [0,0,0,1], "component homogeneous row")
            if pin in seen:
                raise ValueError("duplicate assembly instance")
            seen.add(pin)
            Compare(list(instance.transform.values[3:12:4]), expected[pin]["position_mm"], "component position")
        if seen != expected.keys() or len(linked) != 2:
            raise ValueError("assembly component roster mismatch")
        doc = qualify(replace(doc, assembly=replace(graph, definitions=tuple(definitions),
                                                  documents=tuple(children.values()))))
        doc.assert_valid()
        if folder.name in doc.to_json(indent=None):
            raise ValueError("temporary assembly path escaped decoding")
        return doc
