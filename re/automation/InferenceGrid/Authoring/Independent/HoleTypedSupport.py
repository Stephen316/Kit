# SPDX-License-Identifier: MIT
"""Read the bounded typed support face reached inside a simple-hole sketch."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import math
import sys

from OperationFields import Require


class _FaceReached(Exception):
    def __init__(self,value):
        self.value=value


class _SketchReached(Exception):
    def __init__(self,value):
        self.value=value


def _Rules(context):
    names=("sgPntPntDist","sgPntPntHorDist","sgPntPntVertDist")
    def patch(rules):
        for rule in rules:
            if rule.ModeValue=="Expression" and any(r.NameValue=="unsupported concrete point distance class" for r in rule.BodyValue):
                exp=rule.ExpressionValue
                yield replace(rule,ExpressionValue=(exp[0],("NotIn",),exp[2],("sequence",tuple(("literal",name) for name in names))))
            else:yield replace(rule,BodyValue=tuple(patch(rule.BodyValue)),OtherValue=tuple(patch(rule.OtherValue)))
    layouts=dict(context.LayoutsValue)
    Require("moExtrusion_c" in layouts and "sgPntPntDist" in layouts and "sk.sgSketch.FUN_4c5a0f00" in layouts,"typed hole prefix grammar unavailable")
    layouts["moSketchHole"]=layouts["moExtrusion_c"]
    layouts["sk.sgSketch.FUN_4c5a0f00"]=tuple(patch(layouts["sk.sgSketch.FUN_4c5a0f00"]))
    for name in names[1:]:layouts[name]=layouts["sgPntPntDist"]
    schemas=dict(context.SchemasValue);schemas.update({"moSketchHole":(1,),names[1]:(1,),names[2]:(1,)})
    virtual=dict(context.VirtualValue);virtual.update({("moSketchHole",key[1]):value for key,value in context.VirtualValue.items() if key[0]=="moExtrusion_c"})
    return replace(context,LayoutsValue=layouts,SchemasValue=schemas,VirtualValue=virtual)


def _Read(raw,sketch_callback=None,expected_owner=None):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
    from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Container.Format import KitResolvedStream
    from convert.adapters.solidworks.Container.LocalFrame import ReadLocalPart
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Resolved.Support.FaceSupport import ReadSupportFace
    from convert.adapters.solidworks.Resolved.Support.FaceFrame import CloseFaceFrame
    from interchange.history import HoleFeature
    from UpToPlaneEnd import OpenTypedPrefix

    Require(isinstance(raw,bytes) and raw,"hole source unavailable")
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    holes=[f for f in doc.feature_timeline if f.attributes.get("native_type")=="Cut" and not f.suppressed
           and (isinstance(f.definition,HoleFeature) or getattr(f.definition,"object_data",{}).get("native_class")=="moSketchHole")]
    Require(len(holes)==1 and holes[0].sketch_id,"typed hole owner ambiguous");hole=holes[0];attrs=hole.attributes
    Require(expected_owner is None or hole.id==expected_owner,"requested hole owner differs")
    Require(attrs.get("family_code")==458 and attrs.get("operation_code")==2 and attrs.get("schema_code") in (64,192),"unsupported typed hole")
    sketches=[s for s in doc.sketches if s.id==hole.sketch_id];Require(len(sketches)==1,"typed hole sketch ambiguous");sketch=sketches[0]
    hole_id=attrs.get("native_object_id");sketch_id=sketch.attributes.get("native_object_id")
    Require(type(hole_id) is int and type(sketch_id) is int,"hole or sketch identity absent")
    bosses=[f for f in doc.feature_timeline if f.attributes.get("native_type")=="Extrusion" and not f.suppressed
            and f.attributes.get("native_object_id") in attrs.get("native_dependencies",())]
    Require(len(bosses)==1 and bosses[0].attributes.get("family_code")==320 and bosses[0].attributes.get("operation_code")==0,"typed producer ambiguous")
    boss=bosses[0];boss_id=boss.attributes["native_object_id"]
    archive=SldprtArchive.from_bytes(raw)
    Require(archive.format_version==4 and ContainerMo(archive.streams)==19000 and KitResolvedStream not in archive.streams,"unsupported hole archive generation")
    data=archive.require("Contents/Config-0-ResolvedFeatures")
    reader,count,part=OpenTypedPrefix(archive,data,len(data));context,=reader.BodyReader.args;context=_Rules(context);stack=[]
    expected=("moSketchHole","moProfileFeature_c","moCompRefPlane_c","moRefPlane_c","moFaceRefPlnData_c","moCompFace_c")
    def read_body(current,node):
        stack.append(node)
        try:
            if node.ClassValue.NameValue=="moCompFace_c":
                Require(tuple(n.ClassValue.NameValue for n in stack)==expected,"unsupported typed hole support chain")
                Require(NativeNodeId(stack[0])==hole_id and NativeNodeId(stack[1])==sketch_id,"typed hole sketch chain differs")
                component=stack[2].FieldsValue.get("f58")
                Require(isinstance(component,ArchiveNode) and component.ClassValue.NameValue=="moUnitComponent_c"
                        and component.FieldsValue.get("owner") is part and not component.FieldsValue.get("has_ext"),"support plane is not local")
                fr=stack[2].FieldsValue.get("ff0")
                Require(isinstance(fr,dict) and fr.get("f00")==-1 and type(fr.get("f08")) is int,"support plane is not embedded")
                current_map=current.MapValue
                classes={i:e.EntryValue.NameValue for i,e in current_map.EntryMap.items() if isinstance(e.EntryValue,RuntimeClass)}
                objects={i:e.EntryValue.ClassValue.NameValue for i,e in current_map.EntryMap.items() if isinstance(e.EntryValue,ArchiveNode)}
                cursor=ArchiveCursor(data,current.Cursor.GetOffset(),current_map.CounterValue,classes,objects)
                unit,owner=ReadLocalPart(cursor,19000);Require(owner==current_map.ObjectLookup.get(id(part)),"face component belongs to another part")
                Require(cursor.ReadInts("<B")== (0,),"face alias is unsupported")
                face=ReadSupportFace(cursor);cursor.ReadNull();cap=face["primary"];edges=face["ordered_edges"]
                Require(cap["feature_id"]==boss_id and len(edges)==4 and len({e["occurrence"] for e in edges})==4,"face producer or boundaries differ")
                frame=stack[-2].FieldsValue
                def vector(value):
                    Require(isinstance(value,dict) and set(value)=={"x","y","z"},"typed face frame missing")
                    return [value[k] for k in ("x","y","z")]
                root=vector(frame["root"]);normal=vector(frame["normal"])
                Require(all(type(v) in (int,float) and math.isfinite(v) for v in root+normal)
                        and math.isclose(sum(v*v for v in normal),1,rel_tol=1e-10,abs_tol=1e-10),"typed face frame invalid")
                component_end=cursor.Offset
                CloseFaceFrame(cursor,dict(root_metres=tuple(root),normal_world=tuple(normal)))
                Require(cursor.ReadInts("<i")== (0,),"unsupported face component axis")
                value=dict(source=sha256(raw).hexdigest(),hole=hole.id,sketch=sketch.id,producer=boss.id,
                           hole_name=hole.name,sketch_name=sketch.name,producer_name=boss.name,
                           frame=dict(root_m=root,normal=normal),
                           native_reference=dict(producer_id=cap["feature_id"],file_ref_object=cap["file_ref_object"],time_word=cap["time_word"],
                               occurrence=cap["occurrence"],ordered_edge_occurrences=[e["occurrence"] for e in edges]),
                           spans=dict(component=[node.StartOffset,component_end],wrapper=[stack[-2].StartOffset,cursor.Offset],face=[face["offset"],face["end"]],
                                      cap=[cap["offset"],cap["end"]],edges=[[e["offset"],e["end"]] for e in edges]),
                           graph_path=list(expected),native_face_correspondence="not_established")
                raise _FaceReached(value)
            result=ReadBodyMut(context,current,node)
            if sketch_callback is not None and tuple(n.ClassValue.NameValue for n in stack)==("moSketchHole","moProfileFeature_c","sgSketch"):
                Require(NativeNodeId(stack[0])==hole_id and NativeNodeId(stack[1])==sketch_id,"typed hole sketch chain differs")
                info=dict(source=sha256(raw).hexdigest(),hole=hole.id,sketch=sketch.id,producer=boss.id,
                          native_hole_id=hole_id,native_sketch_id=sketch_id,native_producer_id=boss_id)
                raise _SketchReached(sketch_callback(node,current,info))
            return result
        finally:stack.pop()
    reader.BodyReader=read_body
    try:
        for _ in range(count):ReadNodeMut(reader)
    except _FaceReached as reached:
        return dict(status="typed_support_candidate",**reached.value,publication=False,native_acceptance="not_established")
    except _SketchReached as reached:
        return reached.value
    raise ValueError("typed hole support face was not reached")


def Extract(raw):
    return _Read(raw)


def ReadSketch(raw,callback,expected_owner=None):
    Require(callable(callback),"sketch callback unavailable")
    return _Read(raw,sketch_callback=callback,expected_owner=expected_owner)


def CompareNative(sample,build):
    from SketchHoleFrame import Frame
    from SketchHoleProfile import Typed as TypedProfile
    from SketchCircleGeometry import Close
    Require(isinstance(sample,dict) and isinstance(build,str) and build and sample.get("build")==build
            and isinstance(sample.get("raw"),bytes) and sha256(sample["raw"]).hexdigest()==sample.get("source"),"native sample source or build differs")
    native=sample["native"];Require(native.get("open_status")=={"errors":0,"warnings":0},"native reopen unhealthy")
    value=Extract(sample["raw"]);profile=TypedProfile(sample["raw"])
    Require(value["hole"]==profile["feature"] and value["sketch"]==profile["owner"],"typed profile identity differs")
    sketches=[s for s in native["sketches"] if s["name"]==value["sketch_name"]]
    producers=[f for f in native["feature_tree"] if f["name"]==value["producer_name"] and f["type"]=="Extrusion"]
    holes=[f for f in native["feature_tree"] if f["name"]==value["hole_name"] and f["type"]=="SketchHole"]
    Require(len(sketches)==len(producers)==len(holes)==1 and not any(f[k] for f in producers+holes for k in ("suppressed","error_code","warning")),"native hole owners differ")
    Require({value["sketch_name"],value["producer_name"]}<=set(holes[0]["parents"]),"native hole parent relationship differs")
    frame=Frame(sketches[0],profile)
    Require(Close([1000*x for x in value["frame"]["root_m"]],frame["origin"]) and Close(value["frame"]["normal"],frame["normal"]),"native and typed support frame differ")
    owner=sketches[0].get("support_face_owner");owner_status="not_established"
    if owner is not None:
        Require(isinstance(owner,dict) and owner.get("status") in ("measured","held"),"native support owner receipt contradicts face support")
        if owner["status"]=="measured":
            Require(owner.get("support_type")==2 and owner.get("feature_name")==value["producer_name"] and owner.get("feature_type")=="Extrusion","native support producer contradicts typed face")
            owner_status="measured_same_feature"
    return dict(status="typed_support_frame_matched",source=sample["source"],checkpoint=sample["checkpoint"],build=build,
                typed=value,native_producer_status=owner_status,native_face_correspondence="not_established",
                publication=False,native_acceptance="not_established")


def ReadWorking(reader,path,source_pin,owner):
    from OperationFields import ReadBytes
    from ProgressCapture import Worktree
    Require(isinstance(reader,dict) and set(reader)=={"root","revision","manifest_sha256"},"invalid working reader pin")
    root=Path(reader["root"]).absolute();Require(root.resolve(strict=True)==root,"working reader redirected")
    Worktree(root,reader["revision"]);manifest=ReadBytes(root/"re/automation/Corpus.json")
    Require(sha256(manifest).hexdigest()==reader["manifest_sha256"],"working reader manifest changed")
    sys.path.insert(0,str(root/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong working reader")
    path=Path(path).absolute();raw=ReadBytes(path);Require(sha256(raw).hexdigest()==source_pin,"working source changed")
    value=Extract(raw);Require(value["source"]==source_pin and value["hole"]==owner,"working hole owner differs")
    Require(ReadBytes(path)==raw and ReadBytes(root/"re/automation/Corpus.json")==manifest,"working input changed")
    Worktree(root,reader["revision"])
    return value
