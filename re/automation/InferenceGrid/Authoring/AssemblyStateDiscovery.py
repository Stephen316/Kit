# SPDX-License-Identifier: MIT
"""Cross fixed and floating assembly edits without admitting a decoder rule."""
from hashlib import sha256
from Records import digest


def StateEvidence(sources,reads,evidence):
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Format import KitDocStream
    if not any("fixed" in item for read in reads.values() for item in read["components"]):
        return None
    hold=dict(status="held",publication=False,registry_admission=False)
    try:
        names=["assembly-component-state-solidworks-"+case+".SLDASM"
               for case in ("baseline-a","baseline-b","edit-fixed-changed")]
        if set(names)!=sources.keys() or reads.keys()!=sources.keys() or evidence.keys()!=sources.keys():
            raise ValueError("state comparison requires two baselines and one fixed edit")
        streams=[]
        pins=[]
        base=None
        states=[]
        bindings=set()
        for name in names:
            raw=sources[name]
            pin=sha256(raw).hexdigest()
            native=evidence[name]
            if (native["source_sha256"]!=pin or native["independent"] is not True
                    or native["feature_family"]!="assembly-component-state"
                    or native["observations"]!=reads[name]):
                raise ValueError("assembly state receipt mismatch")
            bindings.add((native["capture_result_sha256"],native["report_sha256"],native["bundle_sha256"]))
            first,second=reads[name]["components"]
            if first["fixed"] is not True or type(second["fixed"]) is not bool or second["parameter"]!="second_component":
                raise ValueError("unbound assembly state")
            geometry=[first,{k:v for k,v in second.items() if k!="fixed"}]
            if base is not None and base!=geometry:
                raise ValueError("component identity or geometry changed with fixation")
            base=geometry
            states.append(second["fixed"])
            archive=SldprtArchive.from_bytes(raw)
            if archive.get(KitDocStream) is not None:
                raise ValueError("embedded document cannot support assembly discovery")
            streams.append(archive.streams)
            pins.append(pin)
        if len(bindings)!=1 or states[0]!=states[1] or states[1]==states[2] or pins[2] in pins[:2]:
            raise ValueError("no isolated native fixation edit")
        candidates=[]
        skipped=[]
        for key in sorted(set().union(*streams)):
            if key!="Contents/Config-0" and not key.startswith("Contents/Config-0-"):
                continue
            if any(key not in stream for stream in streams):
                skipped.append(key)
                continue
            a,b,c=[stream[key] for stream in streams]
            if len(a)!=len(b) or len(a)!=len(c) or len(a)>8*1024*1024:
                skipped.append(key)
                continue
            for index,(left,repeat,right) in enumerate(zip(a,b,c)):
                flips=(left^right)&~(left^repeat)
                while flips:
                    mask=flips&-flips
                    candidates.append([key,len(a),index,mask,bool((left if states[0] else right)&mask)])
                    if len(candidates)>4096:
                        raise ValueError("assembly state comparison exceeded candidate limit")
                    flips^=mask
        return dict(hold,status="discovery" if candidates else "held",candidates=candidates,
                    skipped=skipped,baseline_fixed=states[0],position_mm=second["position_mm"],
                    component=second["sha256"],sources=pins,binding=list(next(iter(bindings))),
                    reason="independent ownership and qualification required" if candidates else "no stable aligned switch")
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
        return dict(hold,reason=str(exc)[:240])


def Cross(rows):
    result=dict(status="held",publication=False,registry_admission=False,inputs=[digest(x) for x in rows])
    if len(rows)!=2 or any(x["status"]!="discovery" for x in rows):
        return dict(result,reason="two complete fixation experiments required")
    a,b=rows
    if (a["baseline_fixed"]==b["baseline_fixed"] or a["position_mm"]==b["position_mm"]
            or a["component"]!=b["component"] or set(a["sources"]) & set(b["sources"])
            or a["binding"]==b["binding"]):
        return dict(result,reason="state experiments are not reciprocal disjoint saves")
    common=sorted(set(map(tuple,a["candidates"])) & set(map(tuple,b["candidates"])))
    return dict(result,candidates=common,reason="typed ownership and new held-out saves required" if common
                else "no stable candidate across both placements")
