# SPDX-License-Identifier: MIT
"""Bounded single-direction cut after a blind boss, independent of display names."""
from math import isfinite
from struct import unpack_from
from convert.adapters.solidworks import SldprtArchive
from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
from convert.adapters.solidworks.Core.Native import DecodeNative, EndSpec, ParseNames, ParseScalars, DepthCopies

STREAM="Contents/Config-0-ResolvedFeatures"

def require(ok,reason):
    if not ok: raise ValueError(reason)

def decode(raw):
    a=SldprtArchive.from_bytes(raw)
    for name in ("swXmlContents/KeyWords",STREAM):
        require(name in a.streams,f"cut reader requires stream {name}")
    return streams(a.streams["swXmlContents/KeyWords"],a.streams[STREAM],ParseDisplay(a.get(KInformationStream)))

def streams(words,data,display):
    model=DecodeNative(words,data,Display=display)
    require(len(model.operations)==2,f"cut reader expects exactly two operations (boss and cut); found {len(model.operations)}")
    boss,cut=model.operations
    require(boss.kind=="join" and boss.termination_code==0 and cut.kind=="cut"
        and cut.operation_code==2 and cut.family_code==458 and cut.schema_code==boss.schema_code and cut.schema_code in (64,192)
        and cut.profile_id is not None and cut.dependencies==(boss.object_id,cut.profile_id)
        and cut.native_stream==boss.native_stream==STREAM,"unsupported cut chain")
    profiles=[s for s in model.sketches if s.object_id==cut.profile_id]
    features=[f for f in model.features if f.object_id==cut.object_id]
    require(len(profiles)==1,f"cut profile {cut.profile_id} must match exactly one sketch; found {len(profiles)}")
    require(len(features)==1,f"cut owner {cut.object_id} must match exactly one feature; found {len(features)}")
    profile,=profiles
    feature,=features
    require(feature.properties.get("DissectableChildren")==str(profile.object_id)
        and boss.native_offset<profile.native_offset<feature.native_offset<feature.native_end<=len(data),
        "unbound cut sketch")
    end=EndSpec(data,feature.native_offset,feature.native_end)
    require(end is not None and end.termination_code==cut.termination_code and end.termination_code in (0,1)
        and end.direction_code==end.second_direction_code==0 and end.offset+42<=feature.native_end,
        "unsupported cut termination")
    parent=EndSpec(data,boss.native_offset,feature.native_offset)
    require(parent is not None and parent.termination_code==0 and parent.offset+42<=feature.native_offset,
        "missing boss termination")
    token,flags,count,mode=unpack_from("<HHII",data,end.offset)
    require(0x8000<token<0xffff and flags==mode==0 and count==1,"unsupported compact end specification")
    scalars=[s for s in ParseScalars(data,ParseNames(data)) if feature.native_offset<s.name_offset<feature.native_end]
    depth=None
    offset=None
    if end.termination_code==1:
        require(not scalars and not feature.dimensions and not cut.depth_copies and cut.length_mm is None
            and unpack_from("<IIII",data,end.offset+26)==(0,0x01000001,0,0),
            "through-all has depth or inconsistent tail")
    else:
        require(len(feature.dimensions)==1,f"blind cut requires exactly one dimension; found {len(feature.dimensions)}")
        dim,=feature.dimensions
        matches=[s for s in scalars if s.name==dim.name]
        require(len(matches)==1,f"blind cut dimension {dim.name} requires exactly one scalar; found {len(matches)}")
        scalar,=matches
        depth=scalar.value
        offset=scalar.value_offset
        require(scalar.role=="native" and scalar.object_id is not None and scalar.name_offset<offset and
            dim.kind=="length" and depth is not None and isfinite(depth)
            and depth>0 and offset is not None and end.offset+42<=offset<feature.native_end
            and data[end.offset+26:end.offset+42]==data[parent.offset+26:parent.offset+42],
            "unsupported blind depth")
        if dim.native_offset is None:
            require(dim.native_role is None and dim.native_value is None and display.UnitName=="mm"
                and display.Decimals==2 and dim.value_mm==float(dim.source_text)
                and abs(depth*1000-dim.value_mm)<=0.005+1e-12,"inconsistent metric label")
        else:
            require(dim.native_role=="native" and dim.native_offset==offset and dim.native_value==depth,
                "conflicting depth owner")
        copies=DepthCopies(data,offset)
        require(len(copies)==6 and copies[0].offset==offset and copies[-1].offset+8<=feature.native_end
            and unpack_from("<d",data,copies[-1].offset)[0]==depth,
            "inconsistent blind scalar")
        points=unpack_from("<6d",data,offset+32)
        require(all(isfinite(x) for x in points),"invalid depth coordinates")
        axes=[(a,b) for a,b in zip(points[:3],points[3:]) if a!=b]
        require(len(axes)==1,f"cut endpoints require exactly one changing axis; found {len(axes)}")
        (start,finish),=axes
        require(isfinite(start) and start>depth and finish==start-depth and
            unpack_from("<d",data,copies[-2].offset)[0]==start-finish,"wrong cut endpoints")
    return dict(owner=cut.object_id,profile=cut.profile_id,end_condition=end.termination_code,
        depth_m=depth,termination_offset=end.offset+18,depth_offset=offset,stream=STREAM)
