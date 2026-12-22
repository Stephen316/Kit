# SPDX-License-Identifier: MIT
"""Compare typed dependencies with a strict part timeline without modifying its document."""
from hashlib import sha256
from pathlib import Path


def compare(doc, source, expected):
    from TypedSupports import SldprtArchive, archive_supports

    raw = source.read_bytes()
    if sha256(raw).hexdigest() != expected or doc.source.sha256 != expected:
        raise ValueError("relationship source changed")
    archive = SldprtArchive.from_bytes(raw)
    trace = archive_supports(archive, independent_origin=True)
    result = compare_graph(doc, archive, trace)
    if trace.get("curve_source") and not result["curve_hold"] and not result.get("plane_parent_hold"):
        result["neutral_replay"] = replay_copy(doc, raw, trace, result)
    return result


def compare_graph(doc, archive, trace):
    from TypedSupports import ReadTag, origin_inputs

    if len(doc.configurations) != 1:
        raise ValueError(f"relationship comparison requires exactly one configuration; found {len(doc.configurations)}")
    configuration, = doc.configurations
    if not configuration.active or configuration.attributes.get("native_configuration_id") != 0:
        raise ValueError("relationship comparison requires active Config-0")
    stream = "Contents/Config-0-ResolvedFeatures"
    data = archive.require(stream)

    def bind(rows, kind, identity, name):
        matches = [v for v in rows if v.attributes.get("native_object_id") == identity]
        if len(matches) != 1:
            raise ValueError(f"relationship {kind} {identity} requires exactly one strict owner; found {len(matches)}")
        row, = matches
        if (row.id != f"sldprt:{kind}:{identity}" or row.name != name or not row.provenance
                or row.provenance.native_id != str(identity) or row.provenance.adapter != "solidworks.sldprt"):
            raise ValueError("relationship identity differs from strict document")
        return row

    def feature(identity, name, kind, bounds=None, *, record=None, thin=None):
        step = bind(doc.feature_timeline, "feature", identity, name)
        spans = step.provenance.spans
        if thin:
            if len(spans) != 1:
                raise ValueError(f"thin extrusion {identity} requires exactly one provenance span; found {len(spans)}")
            span, = spans
            if (kind != "Extrusion" or span.record_kind != "typed-archive-object"
                    or [span.offset, span.offset + span.length] != thin):
                raise ValueError("thin extrusion object span differs")
        else:
            records = [s for s in spans if s.record_kind == "feature-record"]
            if len(records) != 1:
                raise ValueError(f"relationship feature {identity} requires exactly one feature-record span; found {len(records)}")
            span, = records
        if record and record != [span.offset, span.offset + span.length]:
            raise ValueError("terminal extrusion record differs from typed object")
        if any(s.stream != stream or not span.offset <= s.offset < s.offset + s.length <= span.offset + span.length
               for s in spans):
            raise ValueError("feature evidence outside strict span")
        if (step.suppressed or step.attributes.get("native_type") != kind
                or span.stream != stream):
            raise ValueError("relationship owner differs from typed feature")
        if bounds:
            start, end = bounds
            if not (start + ReadTag(data, start).size == span.offset < end <= span.offset + span.length):
                raise ValueError("typed relationship outside timeline span")
        return step

    edges = []

    def plane_edges():
        for name, row in trace.get("nested_planes", {}).items():
            owner = feature(row["owner_id"], name, "Plane", row["owner_span"])
            parent = feature(row["parent_id"], row["parent"], "Plane", row["parent_span"])
            datum = feature(row["datum_id"], row["datum"], "Plane")
            ancestor = trace["nested_planes"].get(parent.name)
            direct = f"sldprt:feature:{ancestor['parent_id']}" if ancestor else datum.id
            if not (datum.order < parent.order < owner.order and parent.input_feature_ids in ((datum.id,), (direct,))
                    and owner.input_feature_ids in ((datum.id,), (parent.id,))):
                raise ValueError("unexpected nested plane ancestry")
            yield dict(field="input_feature_ids", owner=owner.id, before=list(owner.input_feature_ids),
                       candidate=[parent.id], changed=owner.input_feature_ids != (parent.id,), evidence=row)

    plane_hold = trace.get("plane_parent_hold")
    if not plane_hold:
        try:
            edges = list(plane_edges())
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
            plane_hold = dict(error=type(exc).__name__, reason=str(exc)[:240] or type(exc).__name__)
    for name, row in trace["supports"].items():
        owner = feature(row["profile_id"], name, "Sketch", row["profile_span"])
        sketch = bind(doc.sketches, "sketch", row["profile_id"], name)
        previous = feature(row["prior_id"], row["prior_plane"], "Plane")
        plane = feature(row["plane_id"], row["plane"], "Plane", row["plane_span"])
        prior = bind(doc.support_planes, "plane", row["prior_id"], row["prior_plane"])
        support = bind(doc.support_planes, "plane", row["plane_id"], row["plane"])
        if (sketch.suppressed or owner.sketch_id != sketch.id or sketch.support_plane_id != prior.id
                or sketch.attributes.get("support_plane_source") != "stream-order"
                or sketch.attributes.get("support_plane_native_id") != row["prior_id"]
                or owner.input_feature_ids != (previous.id,) or plane.order >= owner.order):
            raise ValueError("strict sketch support is inconsistent")
        edges.append(dict(field="support_plane_id", owner=sketch.id, before=prior.id, candidate=support.id,
                          changed=prior.id != support.id, evidence=row))

    if "cap_probe" in trace:
        probe = trace["cap_probe"]
        hold = trace["support_hold"]
        try:
            profile = feature(probe["profile_id"], probe["profile"], "Sketch", probe["start"]["profile_range"])
            sketch = bind(doc.sketches, "sketch", probe["profile_id"], probe["profile"])
            producer = feature(probe["producer_id"], probe["producer"], "Extrusion")
            if (sketch.suppressed or profile.sketch_id != sketch.id or producer.order >= profile.order
                    or profile.input_feature_ids != (producer.id,)
                    or sketch.attributes.get("support_plane_source") != "stream-order"
                    or probe["start"]["cap"]["feature_id"] != probe["producer_id"]):
                raise ValueError("embedded face conflicts with strict sketch or producer")
            if "hole_id" in probe:
                hole = feature(probe["hole_id"], probe["hole"], "Cut", probe["hole_prefix"])
                if (hole.sketch_id != sketch.id or hole.order <= profile.order
                        or hole.input_feature_ids != (producer.id, profile.id)):
                    raise ValueError("nested support conflicts with hole inputs")
                feature(probe["producer_id"], probe["producer"], "Extrusion", probe["start"]["producer_range"])
            hold["cap_candidate"] = dict(**probe, fallback_plane=sketch.support_plane_id)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
            hold["cap_probe_hold"] = str(exc)[:240]

    def add_curve(curve):
        step = feature(curve["owner_id"], curve["owner"], "Curve", curve["prefix_span"])
        parent = feature(curve["source_id"], curve["source"], "Sketch")
        if not parent.sketch_id or trace["supports"][parent.name]["profile_id"] != curve["source_id"]:
            raise ValueError("unbound source sketch")
        if parent.order >= step.order or step.sketch_id not in (None, parent.sketch_id):
            raise ValueError("curve source conflicts with timeline")
        before = list(step.input_feature_ids)
        if any(f.id in before and f.id != parent.id and f.attributes.get("native_type") == "Sketch"
               for f in doc.feature_timeline):
            raise ValueError("another sketch already supplies the curve")
        after = before if parent.id in before else [*before, parent.id]
        edges.append(dict(field="input_feature_ids", owner=step.id, before=before, candidate=after,
                          changed=before != after, evidence=curve))

    curve_hold = trace.get("curve_source_hold")
    if trace.get("curve_source"):
        try:
            add_curve(trace["curve_source"])
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
            curve_hold = dict(error=type(exc).__name__, reason=str(exc)[:240])
    origin_holds = list(trace.get("origin_holds", []))
    for chain in trace.get("origin_chains", []):
        try:
            direct, expanded = origin_inputs(chain)
            steps = {chain[role]: feature(chain[role + "_id"], chain[role], kind,
                                          record=chain.get(role + "_record"),
                                          thin=chain.get("thin_object") if role == "extrusion" else None)
                     for role, kind in (("origin", "Sketch"), ("plane", "Plane"),
                                        ("profile", "Sketch"), ("extrusion", "Extrusion"))}
            support = bind(doc.support_planes, "plane", chain["plane_id"], chain["plane"])
            datum = support
            if "datum" in chain:
                steps[chain["datum"]] = feature(chain["datum_id"], chain["datum"], "Plane")
                datum = bind(doc.support_planes, "plane", chain["datum_id"], chain["datum"])
            origin = steps[chain["origin"]]
            if origin.sketch_id is not None or any(
                    s.attributes.get("native_object_id") == chain["origin_id"] for s in doc.sketches):
                sketch = bind(doc.sketches, "sketch", chain["origin_id"], chain["origin"])
                if origin.sketch_id != sketch.id or sketch.suppressed or sketch.support_plane_id != datum.id:
                    raise ValueError("origin sketch or datum binding differs")
            profile = bind(doc.sketches, "sketch", chain["profile_id"], chain["profile"])
            if (profile.suppressed or profile.support_plane_id != support.id
                    or steps[chain["profile"]].sketch_id != profile.id
                    or steps[chain["extrusion"]].sketch_id != profile.id):
                raise ValueError("extrusion sketch or plane binding differs")
            changes = []
            for name, parents in direct.items():
                step = steps[name]
                before = list(step.input_feature_ids)
                if (any(steps[parent].order >= step.order for parent in parents)
                        or len(set(before)) != len(before)
                        or not set(before) <= {steps[parent].id for parent in parents}):
                    raise ValueError("conflicting origin dependencies")
                after = before + [steps[parent].id for parent in parents if steps[parent].id not in before]
                changes.append(dict(field="input_feature_ids", owner=step.id, before=before, candidate=after,
                                    changed=before != after, evidence=chain, via_profile=expanded[name]))
            edges.extend(changes)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
            origin_holds.append(dict(reason=str(exc)[:240]))
    if not edges and not plane_hold:
        raise ValueError(origin_holds[0]["reason"] if origin_holds else "no completed typed relationships")
    return dict(status="research_candidates", edges=edges, stop=trace["stop"],
                **({"support_hold": trace["support_hold"]} if "support_hold" in trace else {}),
                **({"plane_parent_hold": plane_hold} if plane_hold else {}),
                curve_hold=curve_hold, origin_holds=origin_holds, changed=sum(e["changed"] for e in edges))


def projection_copy(doc, raw):
    """Replay only measured graph changes in memory, without changing strict output."""
    from dataclasses import replace
    from TypedSupports import SldprtArchive, archive_supports

    if sha256(raw).hexdigest() != doc.source.sha256:
        raise ValueError("projection source changed")
    archive = SldprtArchive.from_bytes(raw)
    trace = archive_supports(archive, inventory=True)
    result = compare_graph(doc, archive, trace)
    if result.get("plane_parent_hold"):
        raise ValueError("incomplete projection plane ancestry")
    if result["curve_hold"] or result.get("support_hold"):
        raise ValueError("incomplete projection support or curve evidence")
    source = trace["curve_source"]
    steps = {step.id: step for step in doc.feature_timeline}
    sketches = {sketch.id: sketch for sketch in doc.sketches}
    planes = {plane.id: plane for plane in doc.support_planes}
    if (len(steps), len(sketches), len(planes)) != (len(doc.feature_timeline), len(doc.sketches), len(doc.support_planes)):
        raise ValueError("ambiguous projection identity")
    for row in trace.get("nested_planes", {}).values():
        key = f"sldprt:feature:{row['owner_id']}"
        steps[key] = replace(steps[key], input_feature_ids=(f"sldprt:feature:{row['parent_id']}",))
    linked = set()
    for edge in result["edges"]:
        if edge["field"] != "support_plane_id":
            continue
        row = edge["evidence"]
        sketch = sketches[edge["owner"]]
        step = steps[f"sldprt:feature:{row['profile_id']}"]
        plane = planes[edge["candidate"]]
        if (plane.transform != planes[edge["before"]].transform or plane.transform is None
                or sketch.attributes.get("unframed_support_plane_native_id") is not None):
            raise ValueError("changing the sketch frame requires a geometry replay")
        attrs = dict(sketch.attributes, support_plane_native_id=row["plane_id"],
                     support_plane_source="research-typed-reference")
        sketches[sketch.id] = replace(sketch, support_plane_id=plane.id, attributes=attrs)
        steps[step.id] = replace(step, input_feature_ids=(f"sldprt:feature:{row['plane_id']}",))
        linked.add(step.name)
    curve, = [e for e in result["edges"] if e["field"] == "input_feature_ids" and e["evidence"] is source]
    if linked != set(trace["supports"]) or source["source"] not in linked:
        raise ValueError("missing projection sketch evidence")
    owner = steps[curve["owner"]]
    steps[owner.id] = replace(owner, input_feature_ids=tuple(curve["candidate"]))
    return replace(doc, sketches=tuple(sketches.values()), feature_timeline=tuple(steps.values()))


def verify_projection_copy(doc, candidate, trace):
    from dataclasses import replace

    def Require(condition, reason):
        if not condition:
            raise ValueError(reason)

    candidate.assert_valid()
    supports = {f"sldprt:sketch:{row['profile_id']}": row for row in trace["supports"].values()}
    Require(len(supports) == len(trace["supports"]), "duplicate projection support")
    if replace(candidate, sketches=doc.sketches, feature_timeline=doc.feature_timeline) != doc:
        raise ValueError("unrelated document data changed")
    for old, new in zip(doc.sketches, candidate.sketches, strict=True):
        row = supports.pop(old.id, None)
        if row is None:
            Require(old == new, "unrelated sketch changed")
            continue
        target = f"sldprt:plane:{row['plane_id']}"
        prior, = [p for p in doc.support_planes if p.id == old.support_plane_id]
        plane, = [p for p in candidate.support_planes if p.id == target]
        Require(plane.transform is not None and prior.transform == plane.transform
                and new.support_plane_id == target and plane.name == row["plane"]
                and new.attributes == dict(old.attributes, support_plane_native_id=row["plane_id"],
                                           support_plane_source="research-typed-reference")
                and replace(new, support_plane_id=old.support_plane_id, attributes=old.attributes) == old,
                "sketch support, placement or geometry differs")
    Require(not supports, "missing projection sketch")
    source = trace["curve_source"]
    curve_id = f"sldprt:feature:{source['owner_id']}"
    parent_id = f"sldprt:feature:{source['source_id']}"
    inputs = {f"sldprt:feature:{row['profile_id']}": (f"sldprt:feature:{row['plane_id']}",)
              for row in trace["supports"].values()}
    Require(parent_id in inputs and curve_id not in inputs, "unbound curve source")
    for row in trace.get("nested_planes", {}).values():
        key = f"sldprt:feature:{row['owner_id']}"
        Require(key not in inputs and key != curve_id, "duplicate nested plane owner")
        inputs[key] = (f"sldprt:feature:{row['parent_id']}",)
    curve, = [f for f in doc.feature_timeline if f.id == curve_id]
    prior_inputs = curve.input_feature_ids
    inputs[curve_id] = prior_inputs if parent_id in prior_inputs else (*prior_inputs, parent_id)
    for old, new in zip(doc.feature_timeline, candidate.feature_timeline, strict=True):
        expected = inputs.pop(old.id, old.input_feature_ids)
        Require(new.input_feature_ids == expected and replace(new, input_feature_ids=old.input_feature_ids) == old,
                "unexpected feature change in relationship copy")
    Require(not inputs, "missing relationship owner")


def origin_copy(candidate, graph):
    from dataclasses import replace

    if graph["origin_holds"]:
        raise ValueError("incomplete typed origin chain")
    steps = {step.id: step for step in candidate.feature_timeline}
    targets = {}
    for edge in graph["edges"]:
        if "via_profile" not in edge:
            continue
        key = edge["owner"]
        after = tuple(edge["candidate"])
        if (steps[key].input_feature_ids != tuple(edge["before"])
                or targets.setdefault(key, after) != after):
            raise ValueError("conflicting projection and origin owners")
    if not targets:
        raise ValueError("missing origin bindings")
    for key, parents in targets.items():
        steps[key] = replace(steps[key], input_feature_ids=parents)
    return replace(candidate, feature_timeline=tuple(steps.values()))


def verify_origin_copy(doc, projection, candidate, trace):
    from dataclasses import replace
    from TypedSupports import origin_inputs

    candidate.assert_valid()
    if replace(candidate, feature_timeline=projection.feature_timeline) != projection:
        raise ValueError("origin replay changed unrelated data")
    expected = {}
    steps = {step.name: step for step in doc.feature_timeline}
    if len(steps) != len(doc.feature_timeline) or not trace.get("origin_chains") or trace.get("origin_holds"):
        raise ValueError("ambiguous or missing origin evidence")
    for chain in trace["origin_chains"]:
        direct, _ = origin_inputs(chain)
        for role in ("origin", "plane", "profile", "extrusion", "datum"):
            if role in chain and steps[chain[role]].id != f"sldprt:feature:{chain[role + '_id']}":
                raise ValueError("origin owner identity differs")
        for name, parents in direct.items():
            step = steps[name]
            ids = tuple(steps[parent].id for parent in parents)
            final = step.input_feature_ids + tuple(i for i in ids if i not in step.input_feature_ids)
            if (set(final) != set(ids) or len(final) != len(ids)
                    or expected.setdefault(step.id, final) != final):
                raise ValueError("inconsistent direct origin parents")
    for old, new in zip(projection.feature_timeline, candidate.feature_timeline, strict=True):
        if replace(old, input_feature_ids=expected.pop(old.id, old.input_feature_ids)) != new:
            raise ValueError("unexpected direct origin change")
    if expected:
        raise ValueError("missing origin owner")


def origin_replay(doc, projection, trace, graph):
    try:
        candidate = origin_copy(projection, graph)
        verify_origin_copy(doc, projection, candidate, trace)
        return dict(status="validated_copy", candidate_sha256=document_digest(candidate),
                    changed=[new.name for old, new in zip(projection.feature_timeline, candidate.feature_timeline,
                                                          strict=True) if old != new],
                    publication=False)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, RuntimeError) as exc:
        return dict(status="held", reason=str(exc)[:240] or type(exc).__name__, publication=False)


def document_digest(doc):
    return sha256(doc.to_json(indent=None).encode("utf-8")).hexdigest()


def replay_copy(doc, raw, trace, graph=None):
    scope = "typed_plane_sketch_and_curve_inputs" if trace.get("nested_planes") else "typed_sketch_and_curve_inputs"
    evidence = dict(scope=scope, operation="unverified",
                    curve_suffix=trace["curve_source"]["suffix"], publication=False,
                    transform_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    try:
        candidate = projection_copy(doc, raw)
        verify_projection_copy(doc, candidate, trace)
        if graph is not None and (trace.get("origin_chains") or trace.get("origin_holds")):
            evidence["origin_replay"] = origin_replay(doc, candidate, trace, graph)
        return dict(evidence, status="validated_copy", strict_sha256=document_digest(doc),
                    candidate_sha256=document_digest(candidate))
    except (ImportError, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
            RuntimeError, OverflowError) as exc:
        return dict(evidence, status="held", reason=str(exc)[:240] or type(exc).__name__)


def report(doc, source, expected):
    if (not any(s.attributes.get("support_plane_source") == "stream-order" for s in doc.sketches)
            and not any(f.attributes.get("native_type") == "Extrusion" and f.sketch_id
                        for f in doc.feature_timeline)):
        return {}
    try:
        result = compare(doc, source, expected)
    except (ImportError, OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, RuntimeError) as exc:
        result = dict(status="held", reason=str(exc)[:240])
    return dict(**result, rule_sha256=sha256(Path(__file__).with_name("TypedSupports.py").read_bytes()).hexdigest(),
                source_sha256=expected, document_changed=False, native_acceptance="not_established")


def unresolved(comparison):
    if comparison["status"] == "held":
        yield "comparison", comparison["reason"]
        return
    if comparison["status"] != "research_candidates":
        raise ValueError("unrecognized relationship status")
    replay = comparison.get("neutral_replay")
    if replay and replay["status"] == "held":
        yield "neutral_replay", replay["reason"]
    if replay:
        origin = replay.get("origin_replay")
        if origin and origin["status"] == "held":
            yield "origin", origin["reason"]
        if replay["operation"] == "unverified":
            yield "curve_operation", "reference curve operation unverified"
        if replay["curve_suffix"] == "unread":
            yield "curve_suffix", "reference curve suffix unread"
    for field in ("support_hold", "curve_hold", "plane_parent_hold"):
        if comparison.get(field):
            yield field.removesuffix("_hold"), comparison[field]["reason"]
    for row in comparison.get("origin_holds", []):
        yield "origin", row["reason"]


def discovery(documents, output, revision, digest):
    rule = digest(Path(__file__).with_name("TypedSupports.py"))
    transform = digest(Path(__file__))
    sources = {}
    groups = {}
    unavailable = {}
    for path, entry in sorted(documents.items()):
        if not path.lower().endswith(".sldprt") or not entry.get("strict"):
            continue
        pin = entry["sha256"]
        comparison = entry.get("relationships")
        if not comparison:
            continue
        try:
            if (entry["revision"] != revision or comparison["source_sha256"] != pin
                    or comparison["rule_sha256"] != rule or comparison["document_changed"] is not False
                    or comparison["native_acceptance"] != "not_established"
                    or digest(Path(path)) != pin
                    or digest(output / entry["directory"] / "document.json") != entry["document"]):
                raise ValueError("relationship evidence changed")
            replay = comparison.get("neutral_replay")
            if replay and (replay["transform_sha256"] != transform or replay["publication"] is not False
                           or replay["status"] not in ("validated_copy", "held")
                           or replay["status"] == "validated_copy" and replay["strict_sha256"] != entry["document"]):
                raise ValueError("relationship copy binding changed")
            gaps = set(unresolved(comparison))
            if any(not isinstance(reason, str) or not reason.strip() for _, reason in gaps):
                raise ValueError("missing relationship failure reason")
            if sources.setdefault(pin, gaps) != gaps:
                raise ValueError("conflicting relationship evidence for identical source")
        except (OSError, KeyError, TypeError, ValueError) as exc:
            unavailable[pin] = str(exc)[:240]

    for pin in sorted(sources.keys() - unavailable.keys()):
        for gap in sources[pin]:
            groups.setdefault(gap, []).append(pin)
    ranked = [dict(stage=stage, reason=reason, files=len(pins), sources=pins)
              for (stage, reason), pins in sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))]
    return dict(scope="research_only", capture_authorized=False, reader_revision=revision, rule_sha256=rule,
                compared_sources=len(sources.keys() - unavailable.keys()), unavailable=unavailable, ranked=ranked)
