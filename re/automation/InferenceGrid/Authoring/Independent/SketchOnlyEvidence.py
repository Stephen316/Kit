# SPDX-License-Identifier: MIT
"""Observe the two bodyless sketch controls through their reopened geometry."""
import math
from CaseEvidence import CaseEvidence, BindSamples
from OperationFields import Require, Retained


def Close(a,b):
    return math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)


def ObserveSketch(recipe,raw,native):
    Require(recipe in ("P01","P02") and native["open_status"]=={"errors":0,"warnings":0}
            and native["body_count"]==0 and len(native["sketches"])==1 and native["feature_tree"]
            and all(not f["warning"] and not f["error_code"] for f in native["feature_tree"]),
            "unhealthy sketch-only reopen")
    sketch,=native["sketches"]
    owner,=[f for f in native["feature_tree"] if f["type"]=="ProfileFeature"]
    Require(owner["name"]==sketch["name"] and not owner["suppressed"] and sketch["fully_defined"] is True
            and sketch["constraint_status"]==3 and sketch["region_count"]==1,
            "ambiguous or unconstrained sketch")
    dims={d["name"]:d["system_value"]*1000 for d in owner["dimensions"] if d["driven_state"]==2}
    entities=sketch["entities"]
    Require(len(dims)==len(owner["dimensions"]) and all(math.isfinite(x) and x>0 for x in dims.values())
            and all(not e["construction"] for e in entities),"invalid sketch drivers")
    if recipe=="P01":
        Require(set(dims)=={"width_mm","height_mm"} and len(entities)==4,"not a rectangle control")
        w,h=dims["width_mm"],dims["height_mm"]
        transform=sketch["model_to_sketch_transform"]
        Require(transform[9:]==[0,0,0,1,0,0,0],"unsupported sketch placement")
        vertices=[]
        edges=set()
        lengths=[]
        def vertex(point):
            Require(len(point)==3 and all(math.isfinite(x) for x in point)
                    and Close(sum(point[i]*transform[i*3+2] for i in range(3)),0),"off-plane corner")
            for index,other in enumerate(vertices):
                if all(Close(a,b) for a,b in zip(point,other)):
                    return index
            vertices.append(point)
            return len(vertices)-1
        for e in entities:
            i,j=vertex(e["start_world_mm"]),vertex(e["end_world_mm"])
            Require(e["type"]==0 and i!=j and Close(e["length_mm"],math.dist(vertices[i],vertices[j])),
                    "non-rectangular edge")
            edges.add(tuple(sorted((i,j))))
            lengths.append(e["length_mm"])
        Require(len(vertices)==len(edges)==4 and all(Close(a,b) for a,b in zip(sorted(lengths),sorted([w,h]*2))),
                "rectangle edge roster differs")
        for i in range(4):
            adjacent=[j for j in range(4) if tuple(sorted((i,j))) in edges]
            Require(len(adjacent)==2 and Close(math.dist(*(vertices[j] for j in adjacent)),math.hypot(w,h)),
                    "rectangle diagonal mismatch")
        center=sketch["section_center_world_mm"]
        Require(len(center)==3 and all(Close(x,sum(axis)/4) for x,axis in zip(center,zip(*vertices))),
                "rectangle center mismatch")
        area=w*h
    else:
        Require(set(dims)=={"diameter_mm"} and len(entities)==1,"not a circle control")
        circle,=entities
        radius=dims["diameter_mm"]/2
        Require(circle["type"]==1 and Close(radius,circle["radius_mm"])
                and Close(2*math.pi*radius,circle["length_mm"]) and circle["center_world_mm"]==[0,0,0],
                "different circle geometry")
        area=math.pi*radius**2
    Require(Close(area,sketch["section_area_mm2"]),"reopened section area differs from drivers")
    return dict(raw=raw,native=native)


def TimelineCase(row):
    recipe=row[2]["case"]["recipe"]
    if recipe not in ("P01","P02"):
        return CaseEvidence(row)
    samples=Retained(row,observer=lambda raw,native:ObserveSketch(recipe,raw,native))
    return BindSamples(row,samples)
