"""Find missed parent switches in retained, already exposed structural controls."""
import argparse
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import sys


def rule_pins():
    return {key: sha256((Path(__file__).parent / file).read_bytes()).hexdigest()
            for key, file in (("support_rule_sha256", "TypedSupports.py"),
                              ("geometry_probe_sha256", "CurveGeometry.py"),
                              ("comparison_sha256", "ParentContrasts.py"),
                              ("overlay_sha256", "WorkingRelationships.py"),
                              ("registry_sha256", "RegistryQualification.py"),
                              ("projection_collector_sha256", "../../../CaptureTools/Catalogue/SolidWorks/Programs/FeatureInsertProgram.cs"),
                              ("native_verifier_sha256", "../../../CaptureTools/Catalogue/SolidWorks/VerifySolid.py"),
                              ("parent_check_sha256", "../../../CaptureTools/Catalogue/SolidWorks/CheckFeatureInsert.py"),
                              ("custody_sha256", "ProjectionCustody.py"),
                              ("stage_sha256", "StageProjection.py"),
                              ("exposure_store_sha256", "ExposureStore.py"),
                              ("scalar_exposure_sha256", "ScalarExposure.py"),
                              ("transport_sha256", "../ReplayRetained.py"),
                              ("bundle_sha256", "../ReadNative.py"),
                              ("batch_job_sha256", "../SubmitSolidBatch.py"),
                              ("sources_sha256", "../SolidSources.py"),
                              ("session_sha256", "../../../InferenceSession.py"),
                              ("records_sha256", "../../../Records.py"),
                              ("scoring_sha256", "ScoreProjection.py"))}


def differences(a, b, path=()):
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
        for key in sorted(a):
            yield from differences(a[key], b[key], path + (key,))
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (left, right) in enumerate(zip(a, b)):
            yield from differences(left, right, path + (i,))
    elif type(a) is not type(b) or a != b:
        yield path, a, b


def contrasts(cases):
    for left, right in combinations(sorted(cases), 2):
        a, b = cases[left], cases[right]
        delta = list(differences(a["inputs"], b["inputs"]))
        if len(delta) != 1 or a["context"] != b["context"]:
            continue
        path, before, after = delta[0]
        if not all(isinstance(value, str) and value for value in (before, after)):
            continue
        names = a["native"].keys()
        if names != b["native"].keys() or not {before, after} <= names:
            continue
        changed = {}
        for owner in sorted(names):
            old, new = set(a["native"][owner]), set(b["native"][owner])
            if old - new != {before} or new - old != {after}:
                continue
            changed[owner] = old & new
        for owner, common in changed.items():
            first, second = a["decoded"].get(owner), b["decoded"].get(owner)
            if first is None or second is None:
                outcome = "unresolved_owner"
            elif set(first) - set(second) == {before} and set(second) - set(first) == {after}:
                outcome = "switch_observed"
            else:
                outcome = "missed_switch"
            errors = []
            for name, case, actual in ((left, a, first), (right, b, second)):
                expected = set(case["native"][owner])
                if actual is None or expected != set(actual):
                    errors.append(dict(case=name, unresolved=actual is None,
                                       missing=sorted(expected - set(actual or [])),
                                       extra=sorted(set(actual or []) - expected)))
            yield dict(parent_differences=errors, cases=[left, right], input_path=path, values=[before, after], owner=owner,
                       also_changed_parents=sorted(common & changed.keys()),
                       measured=[a['native'][owner], b['native'][owner]], decoded=[first, second], outcome=outcome)


def unique(rows):
    result = {}
    for name, parents in rows:
        if not name or name in result or len(set(parents)) != len(parents):
            raise ValueError(f"ambiguous feature or parent list: {name}")
        result[name] = sorted(parents)
    return result


def read_case(folder, pin, exposed):
    from RegistryQualification import Load, Require, Digest
    from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads

    report = Load(folder / "structure.json", pin)
    case, receipt, measured = report["case"], report["receipt"], report["measurements"]
    name = folder.name
    Require(report["application"] == "solidworks" and report["verification_mode"] == "fresh_process"
            and name == case["recipe"] == receipt["recipe_id"] == measured["recipe_id"]
            and not receipt["errors"] and not measured["errors"]
            and Digest(case) == Digest(measured["configured_case"])
            and report["configuration_sha256"] == measured["configuration_sha256"] == receipt["configuration_sha256"],
            f"{name}: inconsistent capture")
    reopened = measured["observations"]["reopened_files"]
    files = {f"{name}-solidworks-baseline-{suffix}.SLDPRT" for suffix in ("a", "b")}
    Require(set(reopened) == files, f"{name}: expected two baseline saves")
    Require(set(CheckSolidReads(case, measured["observations"])) == files, "verified archive roster differs")
    inputs = dict(case)
    del inputs["recipe"]
    inputs["options"] = dict(case["options"], program=dict(case["options"]["program"]))
    program = inputs["options"]["program"]
    Require(program.pop("recipe_sha256") == measured["written_recipe_sha256"], "recipe pin differs")
    saves = {}
    for rows in (receipt["native_files"], report["archives"]):
        Require(len(rows) == len(files) and {r["file"] for r in rows} == files, "archive roster differs")
        for row in rows:
            key = row["file"]
            identity = (row["sha256"], row["size_bytes"])
            Require(saves.setdefault(key, identity) == identity and not row["save_errors"], "save differs")
    sources = {}
    for key in sorted(files):
        path = folder / key
        Require(path.resolve(strict=True) == path.absolute(), "redirected archive")
        digest, size = saves[key]
        Require(digest in exposed, "unexposed archive is ineligible for training")
        raw = path.read_bytes()
        Require(len(raw) == size and sha256(raw).hexdigest() == digest, "archive digest differs")
        sources[key] = raw
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    resolved = {key: sha256(SldprtArchive.from_bytes(raw).require("Contents/Config-0-ResolvedFeatures")).hexdigest()
                for key, raw in sources.items()}
    witness = {}
    if (program.get("operation") or {}).get("member") == "InsertProjectedSketch2":
        obs = measured["observations"]
        states = dict(baseline=obs["baseline"], fresh_reopen=obs["fresh_reopen"]["measurements"],
                      unchanged_rebuild=obs["unchanged_rebuild"], **reopened)
        if any("projection_operands" in row for row in states.values()):
            from CaptureTools.Catalogue.SolidWorks.CheckFeatureInsert import CheckProjectionLifecycle
            CheckProjectionLifecycle(program["operation"], obs, required=True)
            witness["projection_normals"] = {key: row["projection_operands"]["face_normal"]
                                             for key, row in states.items()}
    return dict(**witness, inputs=inputs, resolved=resolved, context=[report["capture_tools"], measured["exact_application_build"]],
                recipe_sha256=measured["written_recipe_sha256"], saves=saves, report_sha256=pin,
                **replay_case(name, report, sources))


def inventory_review(doc, tree, native, derived, trace):
    predicted = derived.copy()
    changes = {}
    conflicts = set()
    for chain in trace.get("origin_chains", []):
        for owner, parents in chain["via_profile"].items():
            if (owner not in derived or not set(parents) <= derived.keys()
                    or not set(derived[owner]) <= set(parents)
                    or changes.setdefault(owner, parents) != parents):
                conflicts.add(owner)
    if trace.get("origin_chains") and trace.get("origin_replay", {}).get("status") != "validated_copy":
        conflicts.update(changes)
    if not conflicts:
        predicted.update(changes)

    metadata = []
    manager = trace.get("empty_exploded_views")
    if manager:
        try:
            from convert.adapters.solidworks.Core.CircleOnly.KeywordTimeline import IsEmptyExplode, ProjectKeywords
        except ImportError as exc:
            trace["manager_hold"] = str(exc)[:240]
            manager = None
    if manager and ProjectKeywords(doc) is not doc:
        entry, = [f for f in doc.feature_timeline if IsEmptyExplode(f)]
        name = entry.name
        if (entry.provenance.adapter == "solidworks.sldprt"
                and entry.attributes.get("native_type") == "Exploded Views"
                and entry.attributes.get("native_object_id") == manager["id"]
                and name == f"Exploded Views {manager['id']}"
                and predicted.get(name) == []
                and not any(name in parents for parents in predicted.values())
                and not any(name == f["name"] or name in f["parents"]
                            or f["type"] in ("Exploded Views", "ExplodedViewsFolder") for f in tree)):
            metadata.append(name)

    unresolved = {k: dict(native=native.get(k), predicted=predicted.get(k))
                  for k in sorted(native.keys() | predicted.keys())
                  if k not in metadata and native.get(k) != predicted.get(k)}
    return dict(predicted=predicted, empty_manager_candidates=metadata,
                origin_conflicts=sorted(conflicts), unresolved=unresolved)


def projection_replay(doc, raw, trace, case, reading, predicted):
    from RegistryQualification import ProjectionLinks
    from WorkingRelationships import projection_copy, verify_projection_copy, document_digest

    before = ProjectionLinks(case, reading, doc)
    if not before:
        return None
    try:
        if "plane_parent_hold" in trace:
            raise ValueError("incomplete projection plane ancestry")
        candidate = projection_copy(doc, raw)
        verify_projection_copy(doc, candidate, trace)
        names = {f.id: f.name for f in candidate.feature_timeline}
        actual = unique((f.name, [names[i] for i in f.input_feature_ids]) for f in candidate.feature_timeline)
        if actual != predicted:
            raise ValueError("neutral timeline differs from direct candidate")
        if trace.get("origin_chains") or trace.get("origin_holds"):
            from TypedSupports import SldprtArchive
            from WorkingRelationships import compare_graph, origin_replay
            graph = compare_graph(doc, SldprtArchive.from_bytes(raw), trace)
            trace["origin_replay"] = origin_replay(doc, candidate, trace, graph)
        after = ProjectionLinks(case, reading, candidate)
        if (before.keys() != after.keys() or "graph.projection" in after
                or any(row["status"] != "read" for row in after.values())
                or any(row["status"] == "read" and after[key] != row for key, row in before.items())):
            return dict(status="held", before=before, after=after)
        return dict(status="matched", before=before, after=after,
                    strict_sha256=document_digest(doc), candidate_sha256=document_digest(candidate),
                    recovered=sorted(key for key, row in before.items() if row["status"] == "held"))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        return dict(status="held", before=before, reason=str(exc)[:240])


def replay_case(name, report, sources):
    from RegistryQualification import Require
    from convert import open_document
    from TypedSupports import origin_inputs, read_supports

    observations = []
    traces = {}
    for key, raw in sorted(sources.items()):
        reading = report["measurements"]["observations"]["reopened_files"][key]
        tree = reading["feature_tree"]
        native = unique((f["name"], f["parents"]) for f in tree if not f["suppressed"])
        doc = open_document(raw, source_format="solidworks.sldprt", strict=True,
                            include_brep=False, include_tessellation=False)
        timeline = doc.FeatureTimeline
        names = {f.EntityId: f.EntityName for f in timeline}
        Require(len(names) == len(timeline), "duplicate timeline identity")
        decoded = unique((f.EntityName, [names[i] for i in f.InputFeatureIds]) for f in timeline)
        traces[key] = trace = read_supports(raw)
        for chain in trace.get("origin_chains", []):
            direct, expanded = origin_inputs(chain)
            chain["direct"] = direct
            chain["via_profile"] = expanded
            chain["baseline"] = {k: decoded.get(k) for k in direct}
            chain["matches_native"] = all(native.get(k) == v for k, v in expanded.items())
        candidate = decoded.copy()
        planes = trace.get("nested_planes", {})
        if any(decoded.get(owner) not in ([row["datum"]], [row["parent"]])
               or row["parent"] not in decoded for owner, row in planes.items()):
            trace["plane_parent_hold"] = dict(error="ValueError", reason="nested plane input differs")
        if "plane_parent_hold" not in trace:
            for owner, row in planes.items():
                candidate[owner] = [row["parent"]]
                row["matches_native"] = candidate[owner] == native.get(owner)
        for owner, row in trace["supports"].items():
            if owner not in decoded or row["plane"] not in decoded or decoded[owner] != [row["prior_plane"]]:
                raise ValueError("expected one timeline support and both typed names")
            candidate[owner] = [row["plane"]]
            row["matches_native"] = candidate[owner] == native.get(owner)
        with_source = candidate.copy()
        source = trace.get("curve_source")
        if source:
            owner, sketch = source["owner"], source["source"]
            Require(owner in decoded and sketch in decoded, "curve source absent from timeline")
            with_source[owner] = sorted(set(decoded[owner]) | {sketch})
            measured = set(native.get(owner, []))
            source["matches_native"] = measured.intersection(trace["supports"]) == {sketch}
            source["missing_parents"] = sorted(measured - set(with_source[owner]))
            source["extra_parents"] = sorted(set(with_source[owner]) - measured)
        replay = projection_replay(doc, raw, trace, report["case"], reading, with_source)
        if replay is not None:
            trace["neutral_replay"] = replay
        derived = with_source.copy()
        operation = report["case"].get("options", {}).get("program", {}).get("operation", {})
        if source and operation.get("member") == "InsertProjectedSketch2":
            geometry = trace.get("curve_geometry_probe", {})
            if "endpoints_mm" in geometry or "path_mm" in geometry:
                from CurveGeometry import compare
                try:
                    key_name = "configured_path" if "path_mm" in geometry else "configured_projection"
                    geometry[key_name] = compare(report["case"]["options"], geometry)
                except (ValueError, KeyError, TypeError, IndexError, OverflowError) as exc:
                    geometry["comparison_hold"] = str(exc)[:240]
            support = trace["supports"][sketch]
            plane = support["plane"]
            derived[owner] = sorted(set(with_source[owner]) | {plane})
            trace["via_support"] = dict(
                path=[owner, sketch, plane], direct_plane_reference="unverified",
                missing_parents=sorted(measured - set(derived[owner])),
                extra_parents=sorted(set(derived[owner]) - measured),
                matches_native=source["matches_native"] and support["matches_native"]
                and derived[owner] == native.get(owner))
        inventory = inventory_review(doc, tree, native, derived, trace)
        verdict = {k: v for k, v in (replay or {}).items() if k not in ("strict_sha256", "candidate_sha256")}
        observations.append((native, decoded, candidate, with_source, derived, inventory, verdict))
    Require(len(observations) == 2 and observations[0] == observations[1], f"{name}: repeat saves disagree")
    return dict(application_build=projection_build([report["measurements"]["exact_application_build"]]),
                native=native, decoded=decoded, support_candidate=candidate, source_candidate=with_source,
                derived_candidate=derived, inventory_review=inventory, typed_traces=traces)


def switched_field(operation, path):
    if len(path) != 3:
        return None
    group, index, key = path
    if group == "selections" and key == "name" and operation[group][index]["kind"] == "feature":
        return "curve_source"
    if group == "setup":
        step = operation[group][index]
        if key == "plane" and step["kind"] in ("polyline_sketch", "rectangle_sketch"):
            return "support"
        if key == "from" and step["kind"] == "plane":
            return "plane_parent"
    return None


def nested_evidence(trace, planes):
    if "plane_parent_hold" in trace:
        return False
    rows = trace.get("nested_planes", {})
    wanted = {k: v for k, v in planes.items() if v in planes}
    if not isinstance(rows, dict) or rows.keys() != wanted.keys():
        return False
    identities = {}
    for name, parent in wanted.items():
        row = rows[name]
        if not isinstance(row, dict) or row.get("parent") != parent or row.get("matches_native") is not True:
            return False
        root = parent
        for _ in range(len(planes)):
            if root not in planes:
                break
            root = planes[root]
        if root in planes or row.get("datum") != root:
            return False
        for label, key in ((name, "owner_id"), (parent, "parent_id"), (row["datum"], "datum_id")):
            value = row.get(key)
            if type(value) is not int or value < 0 or identities.setdefault(label, value) != value:
                return False
        for support in trace["supports"].values():
            if support["plane"] == name and support["plane_id"] != row["owner_id"]:
                return False
    return len(set(identities.values())) == len(identities)


def score_pairs(cases, pairs):
    from RegistryQualification import Require

    results = []
    for left, right in pairs:
        operation = cases[left]["inputs"]["options"]["program"]["operation"]
        other = cases[right]["inputs"]["options"]["program"]["operation"]
        (path, before, after), = differences(operation, other)
        kind = switched_field(operation, path)
        Require(kind, "unsupported projection switch")
        support = kind != "curve_source"
        owner = operation["setup"][path[1]]["name"] if support else "RecipeFeature"
        if kind == "plane_parent":
            unchanged = [{k: v for k, v in cases[n]["native"].items() if k != owner} for n in (left, right)]
            Require(unchanged[0] == unchanged[1], "another measured parent changed with the plane")
        checks = []
        for name, target in ((left, before), (right, after)):
            case = cases[name]
            native = case["native"][owner]
            Require(target in native and (after if target == before else before) not in native,
                    "measured parent switch missing")
            if support:
                Require(native == [target], "ambiguous measured support")
            for file, trace in case["typed_traces"].items():
                if kind == "plane_parent":
                    row = None if "plane_parent_hold" in trace else trace.get("nested_planes", {}).get(owner)
                    field = "parent"
                elif support:
                    row, field = trace["supports"].get(owner), "plane"
                else:
                    row, field = trace.get("curve_source"), "source"
                candidate = case["support_candidate" if support else "source_candidate"].get(owner)
                checks.append(dict(case=name, file=file, expected=target,
                                   baseline=case["decoded"].get(owner),
                                   candidate=candidate, missing_parents=sorted(set(native) - set(candidate or [])),
                                   extra_parents=sorted(set(candidate or []) - set(native)),
                                   matched=bool(row and (support or row["owner"] == owner)
                                                and row["matches_native"] is True and row[field] == target
                                                and (not support or candidate == [target]))))
        results.append(dict(cases=[left, right], owner=owner, scope="selected_edge_only", field=kind,
                            checks=checks, status="matched" if len(checks) == 4 and all(c["matched"] for c in checks)
                            else "held"))
    return results


def projection_scores(cases, switches):
    pairs = [s["cases"] for s in switches if not s["also_changed_parents"]
             and s["input_path"][:3] == ("options", "program", "operation")
             and switched_field(cases[s["cases"][0]]["inputs"]["options"]["program"]["operation"], s["input_path"][3:])
             and cases[s["cases"][0]]["inputs"]["options"]["program"]["operation"].get("member") == "InsertProjectedSketch2"]
    return score_pairs(cases, pairs)


def projection_rules(cases, results, fields, pairs):
    """Describe only the reader paths exercised by this replay."""
    definitions = {
        "support": dict(owner="moProfileFeature_c", path="pd_f78.moCompRefPlane_c.ff0.f00",
                        encoding="signed_i32", target="moRefPlane_c",
                        conditions=["local_config_root", "no_external_component", "unique_prior_plane_id"],
                        unverified=["stamp_semantics", "external_support"]),
        "curve_source": dict(owner="moRefCurve_c", path="moConcept_c.f60.list.items[0].o",
                             encoding="archive_node_alias", target="moProfileFeature_c",
                             conditions=["one_item", "zero_tail", "prior_profile_object", "typed_support"],
                             unverified=["concrete_curve_suffix", "subtype", "direct_plane", "target_face"]),
    }
    if "plane_parent" in fields:
        definitions["plane_parent"] = dict(owner="moRefPlane_c", path="f6f8.moFaceRefPlnData_c.f90.f58.ff0.f00",
                                           encoding="signed_i32", target="moRefPlane_c",
                                           conditions=["local_config_root", "no_external_component", "unique_prior_plane_id",
                                                       "nested_offset_plane"],
                                           unverified=["stamp_semantics", "external_support", "plane_construction"])
    builds = sorted({cases[name]["application_build"] for name in results})
    scopes = {tuple(sorted(trace["archive_scope"].items())) for name in results
              for trace in cases[name]["typed_traces"].values()}
    evidence = {}
    for name in results:
        case = cases[name]
        evidence[name] = ({file: row[0] for file, row in case["saves"].items()}
                          if "saves" in case else case["archives"])
    held = sorted(name for name, result in results.items() if result["status"] != "matched")
    rules = {}
    for field, definition in definitions.items():
        failures = [p["cases"] for p in pairs if p["field"] == field and p["status"] != "improved"]
        candidate = fields[field] == "improved" and not held and len(builds) == len(scopes) == 1
        rules[field] = dict(**definition, type="feature_reference", cardinality=1, units=None,
                            trace_path={"support": "supports.*.reference_span", "curve_source": "curve_source.prefix_span",
                                        "plane_parent": "nested_planes.*.reference_span"}[field],
                            status="candidate" if candidate else "held", failed_pairs=failures)
    return dict(direction="read", application_builds=builds, archive_scopes=[dict(s) for s in sorted(scopes)],
                stream="Contents/Config-0-ResolvedFeatures", evidence=evidence, held_cases=held,
                fields=rules, independently_verified=False, publication=False)


def projection_build(builds):
    from RegistryQualification import Require

    values = list(builds)
    Require(values and all(isinstance(v, str) and v.strip() and v == values[0] for v in values),
            "missing or mixed projection application builds")
    return values[0]


def projection_review(cases, scores):
    """Compare projected-sketch ancestry while retaining unrelated document gaps."""
    results = {}
    for name, case in sorted(cases.items()):
        op = case["inputs"].get("options", {}).get("program", {}).get("operation", {})
        if not isinstance(op, dict) or (op.get("owner"), op.get("member")) != ("IModelDoc2", "InsertProjectedSketch2"):
            continue
        sketches = {s["name"]: s["plane"] for s in op["setup"]
                    if s["kind"] in ("polyline_sketch", "rectangle_sketch")}
        source, = [s["name"] for s in op["selections"] if s["kind"] == "feature"]
        planes = {s["name"]: s["from"] for s in op["setup"] if s["kind"] == "plane"}
        expected = {name: [parent] for name, parent in planes.items()}
        expected.update({k: [v] for k, v in sketches.items()})
        expected["RecipeFeature"] = sorted([source, sketches[source], "SeedFeature"])
        native, before, after = case["native"], case["decoded"], case["derived_candidate"]
        changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
        nested = {k for k in expected if k not in sketches and k != "RecipeFeature"
                  and all(t.get("nested_planes", {}).get(k, {}).get("matches_native") is True
                          for t in case["typed_traces"].values())}
        regressions = [k for k in changed if k not in {*sketches, *nested, "RecipeFeature"}
                       or k not in before or after.get(k) != native.get(k)]
        gaps = {k: dict(native=native.get(k), candidate=after.get(k))
                for k in sorted(native.keys() | after.keys()) if native.get(k) != after.get(k)}
        errors = [k for k, parents in expected.items() if native.get(k) != parents
                  or after.get(k) != parents or any(p not in after or p not in native for p in parents)]
        direct = case["source_candidate"].get("RecipeFeature")
        direct_ok = direct in (sorted([source, "SeedFeature"]), expected["RecipeFeature"])
        traces = case["typed_traces"]
        files = case["saves"] if "saves" in case else case["archives"]
        evidence = {}
        for file, trace in traces.items():
            curve = trace.get("curve_source", {})
            path = trace.get("via_support", {})
            evidence[file] = (trace.get("neutral_replay", {}).get("status") == "matched"
                              and nested_evidence(trace, planes)
                              and set(trace["supports"]) == sketches.keys()
                              and all(row["plane"] == sketches[k] and row["matches_native"] is True
                                      for k, row in trace["supports"].items())
                              and curve.get("owner") == "RecipeFeature" and curve.get("source") == source
                              and curve.get("matches_native") is True
                              and path.get("path") == ["RecipeFeature", source, sketches[source]]
                              and path.get("matches_native") is True)
        matched = (len(expected) == len(op["setup"]) + 1 and direct_ok
                   and not regressions and not errors and len(files) == 2
                   and files.keys() == evidence.keys() and all(evidence.values()))
        results[name] = dict(status="matched" if matched else "held", changed=changed,
                             regressions=regressions, parent_errors=errors, source_inputs_ok=direct_ok,
                             repeated_evidence=evidence, remaining_graph_differences=gaps)
    pairs = []
    for score in scores:
        improved = sorted({c["case"] for c in score["checks"]
                           if c["expected"] not in (c["baseline"] or [])})
        passed = (score["status"] == "matched" and improved
                  and all(results.get(k, {}).get("status") == "matched" for k in score["cases"]))
        pairs.append(dict(cases=score["cases"], field=score["field"], baseline_misses=improved,
                          status="improved" if passed else "held"))
    tested = {"support", "curve_source"}
    if any(p["field"] == "plane_parent" for p in pairs):
        tested.add("plane_parent")
    fields = {field: "untested" if not any(p["field"] == field for p in pairs)
              else "improved" if all(p["status"] == "improved" for p in pairs if p["field"] == field)
              else "held" for field in sorted(tested)}
    rules = projection_rules(cases, results, fields, pairs)
    passed = pairs and len(rules["application_builds"]) == 1 and "held" not in fields.values() and all(r["status"] == "matched" for r in results.values())
    return dict(scope="projection_parents_via_support", cases=results, pairs=pairs, fields=fields,
                candidate_rules=rules,
                both_switches_improved=bool(passed and "untested" not in fields.values()),
                status="improved" if passed else "held", direct_plane_reference="unverified")


def registered_plan(proposal, compiled):
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    from RegistryQualification import Digest, Plan, Recipes, Require

    name = proposal["id"]
    builders = dict(Recipes({name}, scope_structure=True))
    if name not in builders:
        return {}
    builder = builders[name]
    Require(Digest(builder.get("insert")) == Digest(proposal), f"{name}: registered setup differs")
    plan = Plan(name, builder)
    Require(plan.get("kind") == "structure", f"{name}: expected a structural plan")
    case = ValidateSolid(plan["cases"]["structure"])
    Require(Digest(case["options"]["program"]) == Digest(dict(compiled, edits=[], variants=[])),
            f"{name}: registry program differs")
    return dict(status="registered_training", registry_plan=plan)


def face_contrasts(cases, review):
    """Report one-axis target contrasts independently of the unchanged parent names."""
    from CurveGeometry import compare

    results = []
    for left, right in combinations(sorted(review["cases"]), 2):
        a, b = cases[left], cases[right]
        delta = list(differences(a["inputs"], b["inputs"]))
        if len(delta) != 1:
            continue
        path, before, after = delta[0]
        if (path != ("options", "program", "operation", "selections", 1, "normal", 2)
                or type(before) not in (int, float) or type(after) not in (int, float)
                or {before, after} != {-1, 1}):
            continue
        issues = []
        if a["context"] != b["context"]:
            issues.append("capture context differs")
        if a["native"] != b["native"]:
            issues.append("native parents changed")
        if len({v for case in (a, b) for v in case["resolved"].values()}) != 4:
            issues.append("repeated resolved stream")
        checks = []
        for name, case, side in ((left, a, before), (right, b, after)):
            if review["cases"][name]["status"] != "matched":
                issues.append(name + ": unresolved ancestry")
            if not (case["saves"].keys() == case["resolved"].keys() == case["typed_traces"].keys()):
                issues.append(name + ": inconsistent save roster")
            normals = case.get("projection_normals", {})
            if (normals.keys() != {"baseline", "fresh_reopen", "unchanged_rebuild", *case["saves"]}
                    or any(len(n) != 3 or not all(type(v) in (float, int) and abs(v - target) < 1e-8
                                                  for v, target in zip(n, (0, 0, side)))
                           for n in normals.values())):
                issues.append(name + ": missing or inconsistent native face observations")
            occurrences = []
            for file, trace in case["typed_traces"].items():
                face = trace.get("curve_face_probe", {})
                geometry = trace.get("curve_geometry_probe", {})
                occurrence = face.get("primary", {}).get("occurrence")
                try:
                    actual = compare(case["inputs"]["options"], geometry)
                    wire = actual["distinguishes_cap"] and geometry.get("configured_projection") == actual
                except (KeyError, ValueError, TypeError, IndexError, OverflowError):
                    wire = False
                ref = geometry.get("face_alias", {}).get("face_object")
                alias = type(ref) is int and ref > 0
                checks.append(dict(case=name, file=file, normal_z=side, occurrence=occurrence,
                                   wire_matches=wire, repeated_reference=alias))
                if (face.get("producer") != "SeedFeature" or type(occurrence) is not int
                        or occurrence not in (0, 1) or not alias or not wire):
                    issues.append(file + ": incomplete or conflicting target evidence")
                occurrences.append(occurrence)
            if len(occurrences) != 2 or occurrences[0] != occurrences[1]:
                issues.append(name + ": inconsistent repeat saves")
        if len({row["occurrence"] for row in checks}) != 2:
            issues.append("no cap occurrence switch")
        results.append(dict(cases=[left, right], input_path=path, checks=checks, issues=issues,
                            evidence="incomplete" if issues else "conditional_switch",
                            status="held", owner_binding="unverified", capture_authorized=False))
    return results


def fresh_cap_pair(case, upper, lower):
    """Change the slope on both sides when the archived cap lacks native operand evidence."""
    from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import INSERT_BUILDERS, descriptor, insert_program
    from RegistryQualification import Digest, Require

    if "projection_normals" in case or len(upper["setup"]) != 2 or upper["controls"]:
        return None
    plane, sketch = upper["setup"]
    if (plane["kind"] != "plane" or plane["from"] != "Front Plane" or sketch["kind"] != "polyline_sketch"
            or sketch["plane"] != plane["name"] or len(sketch["points_mm"]) != 2
            or not all(t.get("curve_geometry_probe", {}).get("configured_projection", {}).get("distinguishes_cap")
                       for t in case["typed_traces"].values())):
        return None
    first, last = sketch["points_mm"]
    middle = (first[1] + last[1]) / 2
    if first[0] == last[0] or abs(middle - last[1]) <= 1e-6:
        return None
    variant = dict(sketch, points_mm=[first, [last[0], middle, last[2]]])
    controls = []
    for side, base in (("upper", upper), ("lower", lower)):
        row = dict(base, setup=[plane, variant], id=upper["id"] + "-slope-" + side)
        program = insert_program(case["inputs"], descriptor(row))
        equivalent = sorted(name for name, builder in INSERT_BUILDERS.items()
                            if Digest(dict(builder["insert"], id=row["id"])) == Digest(row))
        controls.append(dict(recipe=row, program=program, registered_equivalents=equivalent))
    a, b = [item["program"]["operation"] for item in controls]
    original = case["inputs"]["options"]["program"]["operation"]
    change = ("setup", 1, "points_mm", 1, 1)
    Require(list(differences(original, a)) == [(change, last[1], middle)]
            and list(differences(a, b)) == [(("selections", 1, "normal", 2), 1, -1)],
            "unexpected paired cap variation")
    return dict(status="held", capture_authorized=False, reason="legacy_target_unmeasured",
                shared_change=change, controls=controls, required_context="same_capture_tools_and_build")


def face_challenge(cases, review):
    """Select one minimal training contrast for a known projected curve with an unread suffix."""
    from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import INSERT_BUILDERS, descriptor, insert_program
    from RegistryQualification import Digest, Require

    measured = {name for row in face_contrasts(cases, review) for name in row["cases"]}
    eligible = []
    for name, result in review["cases"].items():
        case = cases[name]
        if name in measured or result["status"] != "matched" or name not in INSERT_BUILDERS:
            continue
        if not all(t["curve_source"]["suffix"] == "unread" for t in case["typed_traces"].values()):
            continue
        program = case["inputs"]["options"]["program"]
        op = program["operation"]
        picks = op["selections"]
        faces = [i for i, pick in enumerate(picks) if pick["kind"] == "face"]
        if (len(faces) != 1 or picks[faces[0]].get("normal") != [0, 0, 1]
                or (program.get("seed") or {}).get("kind") != "block"):
            continue
        eligible.append((len(op["setup"]), name, faces[0]))
    if not eligible:
        return None

    _, name, index = min(eligible)
    case = cases[name]
    builder = INSERT_BUILDERS[name]
    original = insert_program(case["inputs"], builder)
    Require(original.pop("recipe_sha256") == case["recipe_sha256"]
            and all(Digest(case["inputs"]["options"]["program"][k]) == Digest(v) for k, v in original.items()),
            "face contrast source differs from measured program")
    picks = list(builder["insert"]["selections"])
    picks[index] = dict(picks[index], normal=[0, 0, -1])
    proposal = dict(builder["insert"], id=f"{name}-opposite-cap", selections=picks)
    compiled = insert_program(case["inputs"], descriptor(proposal))
    delta = list(differences(original, {k: compiled[k] for k in original}))
    path = ("operation", "selections", index, "normal", 2)
    Require(delta == [(path, 1, -1)], "face contrast changed another input")
    matches = sorted(key for key, row in INSERT_BUILDERS.items()
                     if Digest(dict(row["insert"], id=proposal["id"])) == Digest(proposal))
    return dict(stage="curve_suffix", status="held", capture_authorized=False,
                source_recipe=name, sources=sorted(row[0] for row in case["saves"].values()),
                input_path=path, recipe=proposal, program=compiled, registered_equivalents=matches,
                matched_pair=fresh_cap_pair(case, builder["insert"], proposal),
                required_evidence=["successful_projection_both_caps", "reopened_target_face_identity",
                                   "unchanged_source_sketch_and_seed", "typed_target_reference"])


def challenges(cases, switches):
    from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import INSERT_BUILDERS, descriptor, insert_program
    from RegistryQualification import Digest, Require

    measured = {}
    for recipe, case in sorted(cases.items()):
        measured.setdefault(Digest([case["context"], case["inputs"]]), []).append(recipe)
    plans = {}
    skipped = []
    seen = set()
    for switch in switches:
        contrast = {key: switch[key] for key in ("cases", "owner", "input_path")}
        for name in switch["cases"]:
            source = dict(contrast, source_recipe=name)
            key = Digest(source)
            if key in seen:
                skipped.append(dict(source, reason="duplicate_contrast"))
                continue
            seen.add(key)
            if switch["also_changed_parents"]:
                skipped.append(dict(source, reason="shared_parent_also_changed"))
                continue
            if switch["outcome"] != "missed_switch":
                skipped.append(dict(source, reason=switch["outcome"]))
                continue
            if name not in INSERT_BUILDERS:
                skipped.append(dict(source, reason="unsupported_recipe"))
                continue
            builder = INSERT_BUILDERS[name]
            inputs = cases[name]["inputs"]
            program = inputs["options"]["program"]
            original = insert_program(inputs, builder)
            Require(cases[name]["recipe_sha256"] == original.pop("recipe_sha256")
                    and all(Digest(program[k]) == Digest(v) for k, v in original.items()),
                    f"{name}: current recipe differs from measured program")
            setup = list(original["operation"].get("setup", []))
            indices = [i for i, step in enumerate(setup) if step["name"] in switch["values"]]
            if len(indices) != 2 or {setup[i]["name"] for i in indices} != set(switch["values"]):
                skipped.append(dict(source, reason="setup_targets_not_unique"))
                continue
            i, j = indices
            if list(differences(setup[i], setup[j])) != [(("name",), setup[i]["name"], setup[j]["name"])]:
                skipped.append(dict(source, reason="setup_targets_differ_beyond_name"))
                continue
            setup[i], setup[j] = setup[j], setup[i]
            proposal = dict(builder["insert"], id=f"{name}-reverse-order-{key[:16]}", setup=setup)
            compiled = insert_program(inputs, descriptor(proposal))
            reversed_program = dict(program, operation=compiled["operation"])
            reversed_inputs = dict(inputs, options=dict(inputs["options"], program=reversed_program))
            prior = measured.get(Digest([cases[name]["context"], reversed_inputs]))
            if prior:
                skipped.append(dict(source, reason="setup_already_measured", recipes=prior))
                continue
            if proposal["id"] not in INSERT_BUILDERS:
                equivalent = sorted(recipe for recipe, registered in INSERT_BUILDERS.items()
                                    if Digest(dict(registered["insert"], id=proposal["id"])) == Digest(proposal))
                if equivalent:
                    skipped.append(dict(source, reason="setup_already_registered", recipes=equivalent))
                    continue
            Require(proposal["id"] not in plans, "challenge recipe identity collision")
            plans[proposal["id"]] = dict(source, recipe=proposal, program=compiled,
                                         expected_parents=cases[name]["native"][switch["owner"]],
                                         status="proposed_only")
            plans[proposal["id"]].update(registered_plan(proposal, compiled))
    return plans, skipped


def capture_dependencies(registration):
    from subprocess import check_output
    from InferenceGrid.Authoring.SolidSources import ReadSolidPins
    from RegistryQualification import Digest, Require, ROOT

    expected = {"re/automation/FeatureRecipeSpecs.json",
                "re/automation/InferenceGrid/FeatureSpecs.py",
                "re/automation/CaptureTools/Catalogue/Recipes/FeatureInsertRecipes.json"}
    Require(isinstance(registration, dict) and registration.keys() == expected
            and all(isinstance(pin, str) and len(pin) == 64 and all(c in "0123456789abcdef" for c in pin)
                    for pin in registration.values()), "expected three private registration hashes")
    revision = check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip()
    sources = {row["path"]: row["sha256"] for row in ReadSolidPins(revision, ROOT)}
    Require(expected <= sources.keys(), "missing private registration dependency")
    return Digest(sources | registration)


def design_record(designs_path, manifest):
    from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import INSERT_BUILDERS, descriptor, insert_program
    from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
    from RegistryQualification import Digest, Load, Require

    def program(row):
        return {k: v for k, v in insert_program({"parameters": {}}, descriptor(row)).items()
                if k != "recipe_sha256"}

    def identities(value):
        operation = value["operation"]
        Require(len(operation["selections"]) == 2, "expected two projection selections")
        source, face = operation["selections"]
        setup = operation["setup"]
        names = {step["name"]: i for i, step in enumerate(setup)}
        Require(source["kind"] == "feature" and source.get("name") in names and face["kind"] == "face" and
                setup[names[source["name"]]]["kind"] in ("polyline_sketch", "rectangle_sketch") and
                all(step["kind"] in ("plane", "polyline_sketch", "rectangle_sketch") for step in setup),
                "expected one selected projection sketch and one face")
        contract = dict(operation, setup=[], selections=[dict(source, name=None), face])
        normalized = [{k: names.get(v, v) if k in ("name", "plane", "from") else v
                       for k, v in step.items()} for step in setup]
        return Digest(contract), Digest([contract, normalized, names[source["name"]]])

    designs = Load(designs_path, manifest["designs_sha256"])
    Require(designs["schema_version"] == 1, "unsupported design schema")
    rows = {r["id"]: r for r in designs["recipes"]}
    pairs = manifest["pairs"]
    Require(pairs and all(isinstance(pair, list) and len(pair) == 2 for pair in pairs)
            and sorted(name for pair in pairs for name in pair) == sorted(rows)
            and len(rows) == len(designs["recipes"]), "expected disjoint pairs covering every design")
    known = {identities(program(b["insert"])) for b in INSERT_BUILDERS.values()
             if b["insert"]["member"] == "InsertProjectedSketch2" and not b["insert"]["controls"]}
    programs = {}
    for name, row in rows.items():
        Require(name not in KRecipeBuilders and row["owner"] == "IModelDoc2"
                and row["member"] == "InsertProjectedSketch2" and row["seed"] == "block"
                and not row["controls"], "expected unregistered static projection controls")
        programs[name] = program(row)
    pins = {name: Digest(value) for name, value in programs.items()}
    shapes = {identities(value) for value in programs.values()}
    Require({contract for contract, _ in shapes} <= {contract for contract, _ in known},
            "projection contract differs from registered controls")
    Require(len(shapes) == len(rows) and known.isdisjoint(shapes),
            "repeated or registered projection program")
    for left, right in pairs:
        changes = list(differences(programs[left], programs[right]))
        Require(len(changes) == 1, "expected one changed projection input")
        path, before, after = changes[0]
        operation = programs[left]["operation"]
        choices = {step["name"]: step for step in operation["setup"]}
        Require(isinstance(before, str) and isinstance(after, str) and before in choices and after in choices and
                list(differences(choices[before], choices[after])) == [(("name",), before, after)],
                "alternatives must differ only in name")
        kind = switched_field(operation, path[1:]) if path[0] == "operation" else None
        selected = choices[operation["selections"][0]["name"]]
        if kind == "plane_parent":
            owner = operation["setup"][path[2]]["name"]
            prior = {step["name"] for step in operation["setup"][:path[2]]}
            Require(owner == selected["plane"] and {before, after} <= prior and choices[before]["kind"] == "plane",
                    "expected a direct switch between two preceding planes under the selected sketch")
        else:
            Require((kind == "curve_source" and choices[before]["kind"] in ("polyline_sketch", "rectangle_sketch"))
                    or (kind == "support" and choices[before]["kind"] == "plane"
                        and operation["setup"][path[2]]["name"] == selected["name"]),
                    "expected a selected source or its support to switch")
    registration = manifest.get("registration_sha256")
    record = dict(projection_version=7, shape_tokens=sorted("shape:" + v for _, v in shapes), registration_sha256=registration,
                  capture_dependencies_sha256=capture_dependencies(registration),
                  training=manifest["training"], **rule_pins(), reader_revision=manifest["reader_revision"],
                  designs_sha256=manifest["designs_sha256"], pairs=pairs, programs=pins)
    tokens = ["shape:" + v for _, v in sorted(shapes)] + ["recipe:" + name for name in rows]
    return record, tokens


def bind_training(manifest, reader, database):
    from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import INSERT_BUILDERS, descriptor
    from RegistryQualification import Load, Require
    from ScoreProjection import exclusions

    spec = manifest["training"]
    path = Path(spec["catalogue"])
    Require(path.resolve(strict=True) == path, "expected absolute training catalogue")
    pin = spec["catalogue_sha256"]
    seen = exclusions(path, pin)
    expected = {name: descriptor(b["insert"])["written_recipe_sha256"]
                for name, b in INSERT_BUILDERS.items() if b["insert"]["member"] == "InsertProjectedSketch2"}
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "unexpected training reader")
    tokens = set()
    covered = set()
    regressions = {}
    originals = {}
    for location, digest in sorted(spec["manifests"].items()):
        parent = Path(location)
        Require(parent.resolve(strict=True) == parent, "expected absolute training manifest")
        training = Load(parent, digest)
        Require(training["reader_revision"] == manifest["reader_revision"], "training reader differs")
        cases = {}
        for name, report_pin in training["reports"].items():
            Require(name in expected, "unregistered projection training case")
            case = read_case(parent.parent / name, report_pin, seen)
            Require(case["recipe_sha256"] == expected[name], "training program differs")
            cases[name] = case
            for file, (archive, _) in case["saves"].items():
                replay = case["typed_traces"][file]["neutral_replay"]
                Require(replay["status"] == "matched", "original projection replay held")
                proof = dict(case=name, file=file, report_sha256=report_pin,
                             strict_sha256=replay["strict_sha256"], candidate_sha256=replay["candidate_sha256"],
                             recovered=replay["recovered"],
                             preserved=sorted(k for k, v in replay["before"].items() if v["status"] == "read"))
                Require(originals.setdefault(archive, proof) == proof, "conflicting original projection save")
            covered.add(name)
            tokens.update("archive:" + row[0] for row in case["saves"].values())
            tokens.update("resolved:" + value for value in case["resolved"].values())
        review = projection_review(cases, projection_scores(cases, list(contrasts(cases))))
        Require(cases and review["cases"].keys() == cases.keys()
                and all(row["status"] == "matched" for row in review["cases"].values())
                and all(row["status"] == "improved" for row in review["pairs"]),
                "projection regression controls incomplete or held")
        regressions[location] = review
    Require({row["field"] for review in regressions.values() for row in review["pairs"]}
            >= {"support", "curve_source"}, "missing projection regression pair")
    Require(covered and covered == set(expected), "projection training roster incomplete")
    Require(seen == exclusions(path, pin), "training history changed while reserving")
    build = projection_build(value for review in regressions.values()
                             for value in review["candidate_rules"]["application_builds"])
    scopes = [review["candidate_rules"]["archive_scopes"] for review in regressions.values()]
    Require(all(len(scope) == 1 and scope == scopes[0] for scope in scopes), "mixed training archive versions")
    return dict(application_build=build, archive_scopes=scopes[0], store=str(database), registry=str(path.parents[2]), catalogue=str(path), catalogue_sha256=pin,
                checkpoint=Load(path, pin)["exposure_checkpoint"], manifests=spec["manifests"],
                tokens=sorted(tokens), regressions=regressions, originals=originals)


def check_training(store, record):
    from ScoreProjection import exclusions
    from RegistryQualification import Require

    training = record["training"]
    database = Path(store.db.execute("PRAGMA database_list").fetchone()[2])
    Require(database.resolve(strict=True) == Path(training["store"]), "projection store differs")
    exclusions(Path(training["catalogue"]), training["catalogue_sha256"], training)
    store.CheckOwner("projection", training["tokens"], "training")


def reserve_designs(args, manifest, reader):
    from contextlib import closing
    from RegistryQualification import Clean, Require, WriteNew
    from ExposureStore import ExposureStore

    record, tokens = design_record(args.reserve_designs, manifest)
    Require(args.store.is_dir() and not args.output.exists() and not args.output.is_symlink(),
            "use an existing evidence directory and unused report path")
    database = args.store.resolve() / "Exposure.sqlite3"
    Require(not database.is_symlink() and args.output.resolve() not in
            {Path(str(database) + suffix) for suffix in ("", "-wal", "-shm", "-journal")},
            "redirected exposure store or conflicting report path")
    record["training"] = bind_training(manifest, reader, database)
    with closing(ExposureStore(database)) as store:
        Require(not store.Reserve("projection", record["training"]["tokens"], "training", all_or_none=True),
                "training overlaps an existing reservation")
        check_training(store, record)
        baseline = store.Freeze(record, {})
        Require(not store.Reserve("projection", tokens, baseline, all_or_none=True),
                "projection reserved for another baseline")
        Require(store.Frozen(baseline) == record, "reservation differs")
        Clean(reader, record["reader_revision"])
        store.CheckOwner("projection", tokens, baseline)
        WriteNew(args.output, dict(record, baseline=baseline, status="designs_reserved",
                                   publication=False, native_acceptance="not_established"))


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from RegistryQualification import Clean, Load, Require, WriteNew, ROOT
    sys.path.append(str(ROOT / "re/automation"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("reader", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reserve-designs", type=Path)
    parser.add_argument("--store", type=Path)
    args = parser.parse_args()
    Require(bool(args.reserve_designs) == bool(args.store), "reservation requires designs and store together")
    manifest = Load(args.manifest)
    root = args.reader.resolve(strict=True)
    revision = manifest["reader_revision"]
    Clean(root, revision)
    if args.reserve_designs:
        sys.path.append(str(Path(__file__).resolve().parent.parent))
        return reserve_designs(args, manifest, root)
    pins = rule_pins()
    sys.path.insert(0, str(root / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root / "src"), "unexpected reader")
    catalogue = Load(Path(manifest["catalogue"]), manifest["catalogue_sha256"])
    exposed = set(catalogue["exposed_sources"])
    cases = {}
    seen = set()
    for name, pin in sorted(manifest["reports"].items()):
        Require(name and name not in (".", "..") and Path(name).name == name, "invalid case path")
        case = read_case(args.manifest.parent / name, pin, exposed)
        for digest, _ in case["saves"].values():
            Require(digest not in seen, "repeated archive digest")
            seen.add(digest)
        cases[name] = case
    switches = list(contrasts(cases))
    replay = {name: dict(case, decoded=case["support_candidate"]) for name, case in cases.items()}
    sources = {name: dict(case, decoded=case["source_candidate"]) for name, case in cases.items()}
    derived = {name: dict(case, decoded=case["derived_candidate"]) for name, case in cases.items()}
    proposals, skipped = challenges(cases, switches)
    scores = projection_scores(cases, switches)
    review = projection_review(cases, scores)
    face = face_challenge(cases, review)
    Clean(root, revision)
    Require(pins == rule_pins(), "support rule changed during replay")
    WriteNew(args.output, dict(**pins, scope="training_only", publication=False, reader_revision=revision,
                               catalogue_sha256=manifest["catalogue_sha256"], cases=cases, switches=switches,
                               support_switches=list(contrasts(replay)), source_switches=list(contrasts(sources)),
                               derived_switches=list(contrasts(derived)), pair_scores=scores,
                               projection_review=review, face_challenge=face, face_contrasts=face_contrasts(cases, review),
                               challenges=proposals, skipped_challenges=skipped))


if __name__ == "__main__":
    main()
