# SPDX-License-Identifier: MIT
from math import isclose, isfinite

def CheckAssemblyMateIdentity(case, observed, reference):
    expected={reference(case["prerequisites"],case["parameters"][name]) for name in ("first_component","second_component")}
    if len(expected)!=2:
        raise ValueError("mate fixture requires distinct pinned sources")
    identity=observed["assembly_mate_identity"]
    expected_type={"assembly-coincident-face-qualification":0,"assembly-concentric-face-qualification":1,"assembly-perpendicular-face-qualification":2}.get(case["recipe"],3)
    def Check(reading):
        if reading.get("status")!="observed" or reading.get("native_to_archive_correspondence")!="not_established":
            raise ValueError("mate identity held")
        mates=reading["mates"]
        if len(mates)!=1 or mates[0].get("status")!="observed" or mates[0].get("mate_type")!=expected_type or mates[0].get("endpoint_count")!=2:
            raise ValueError("expected one two-face fixture mate")
        if mates[0].get("error_code")!=0 or mates[0].get("warning") is not False or mates[0].get("suppressed") is not False or mates[0].get("alignment")!=0:
            raise ValueError("mate is suppressed, misaligned, or reports an error")
        ends=mates[0]["endpoints"]
        if len(ends)!=2 or {row.get("index") for row in ends}!={0,1} or {row.get("component_source_sha256") for row in ends}!=expected:
            raise ValueError("mate endpoint sources differ")
        for row in ends:
            if row.get("status")!="observed" or row.get("fixture_expected_cylinder" if expected_type==1 else "fixture_expected_perpendicular_face" if expected_type==2 else "fixture_expected_cap") is not True or not row.get("configuration") or not row.get("feature_name") or not row.get("feature_type"):
                raise ValueError("mate endpoint is not the selected cap")
            if row.get("face_numeric_identity",{}).get("status")!="observed" or any(row.get(key,{}).get("status")!="observed" for key in ("component_reference","face_reference","feature_reference")):
                raise ValueError("mate endpoint identity unavailable")
        if expected_type==2:
            first=reference(case["prerequisites"],case["parameters"]["first_component"])
            for row in ends:
                normal=row.get("face_normal")
                target=(0,0,1) if row["component_source_sha256"]==first else (0,1,0)
                if (not isinstance(normal,(list,tuple)) or len(normal)!=3 or
                        any(type(v) not in (int,float) or not isfinite(v) for v in normal) or
                        any(not isclose(v,w,abs_tol=1e-8,rel_tol=0) for v,w in zip(normal,target,strict=True))):
                    raise ValueError("perpendicular native face normals differ")
        if expected_type==1:
            cylinders=[row.get("cylinder_params_m") for row in ends]
            if any(not isinstance(v,(list,tuple)) or len(v)!=7 or any(type(n) not in (int,float) or not isfinite(n) for n in v) for v in cylinders):
                raise ValueError("concentric cylinder parameters unavailable")
            if any(not isclose(abs(v[5]),1,abs_tol=1e-8,rel_tol=0) or not all(isclose(v[i],0,abs_tol=1e-8,rel_tol=0) for i in (3,4)) for v in cylinders):
                raise ValueError("concentric cylinder axes differ from fixture")
            if any(not isclose(cylinders[0][i],cylinders[1][i],abs_tol=1e-8,rel_tol=0) for i in (0,1)) or any(not isclose(v,w,abs_tol=1e-8,rel_tol=0) for v,w in zip(sorted(x[6] for x in cylinders),(0.003,0.005),strict=True)):
                raise ValueError("concentric cylinder locations or radii differ")
        if expected_type==0:
            boxes=[row.get("face_box_m") for row in ends]
            if any(not isinstance(box,(list,tuple)) or len(box)!=6 or any(type(v) not in (int,float) or not isfinite(v) for v in box) for box in boxes):
                raise ValueError("coincident face bounds unavailable")
            if not all(isclose(box[2],box[5],abs_tol=1e-8,rel_tol=0) for box in boxes) or not isclose(boxes[0][2],boxes[1][2],abs_tol=1e-8,rel_tol=0):
                raise ValueError("coincident caps are not on the same plane")
    for key in ("baseline","fresh_reopen","unchanged_rebuild"):
        Check(identity[key])
    edits=identity["edits"]
    expected_edits=[e["parameter"] for e in case["options"]["program"]["edits"]]
    if [e["parameter"] for e in edits]!=expected_edits:
        raise ValueError("mate edit roster differs")
    for edit in edits:
        Check(edit["edited"]); Check(edit["restored"])
    reopened=identity["reopened_files"]
    if set(reopened)!=set(observed["reopened_files"]):
        raise ValueError("mate reopen roster differs")
    for reading in reopened.values():
        Check(reading)
