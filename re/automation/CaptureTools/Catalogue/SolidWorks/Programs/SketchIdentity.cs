// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    object IdentityRef(IModelDoc2 Document,object Entity)
    {
        if(Entity==null) return Row("status","missing_entity");
        try {
            var Bytes=Document.Extension.GetPersistReference3(Entity) as byte[];
            return Bytes==null || Bytes.Length==0 ? Row("status","api_unavailable")
                : Row("status","observed","token",Convert.ToBase64String(Bytes));
        } catch(COMException Error) { return Row("status","api_unavailable","hresult",Error.ErrorCode); }
    }

    object IdentityEntity(IModelDoc2 Document,object Entity)
    {
        var Point=Entity as ISketchPoint;
        var Segment=Entity as ISketchSegment;
        if(Point!=null || Segment!=null) {
            var Result=Point!=null ? IdentityOwner(Document,()=>Point.GetSketch(),"ISketchPoint.GetSketch/QueryInterface:IFeature")
                : IdentityOwner(Document,()=>Segment.GetSketch(),"ISketchSegment.GetSketch/QueryInterface:IFeature");
            Result["domain"]=Point!=null?"point":"segment";
            Result["id"]=Point!=null?Point.GetID():Segment.GetID();
            if(Segment!=null && Point==null) Result["type"]=Segment.GetType();
            Result["reference"]=IdentityRef(Document,Entity);
            return Result;
        }
        return Row("domain","external_or_unsupported","reference",IdentityRef(Document,Entity),
            "owner_scope",Row("status","unsupported_entity","source","unsupported"));
    }

    object IdentityOperands(IModelDoc2 Document,Func<object> Read,string Stage)
    {
        object Value;
        try { Value=Read(); }
        catch(Exception Error) { return Row("status","api_error","stage",Stage,"error_class",Error.GetType().Name,"hresult",Marshal.GetHRForException(Error),"items",new object[0]); }
        if(Value==null) return Row("status","null_result","stage",Stage,"items",new object[0]);
        object[] Values;
        try {
            if(!(Value is System.Array)) return Row("status","unexpected_result","stage",Stage,"items",new object[0]);
            Values=Array(Value);
        } catch(Exception Error) { return Row("status","api_error","stage",Stage+".enumerate","error_class",Error.GetType().Name,"hresult",Marshal.GetHRForException(Error),"items",new object[0]); }
        var Items=new List<object>();
        foreach(var Entity in Values) {
            try { Items.Add(IdentityEntity(Document,Entity)); }
            catch(Exception Error) { Items.Add(Row("domain","observation_gap","stage",Stage+".entity","error_class",Error.GetType().Name,"hresult",Marshal.GetHRForException(Error))); }
        }
        return Row("status","observed","stage",Stage,"items",Items);
    }

    object IdentityRelation(IModelDoc2 Document,ISketchRelation Relation)
    {
        var Current=(Dictionary<string,object>)IdentityOperands(Document,()=>Relation.GetEntities(),"GetEntities");
        var Definition=IdentityOperands(Document,()=>Relation.GetDefinitionEntities2(),"GetDefinitionEntities2");
        return Row("type",Relation.GetRelationType(),"entity_types",Relation.GetEntitiesType(),
            "parameter",IdentityRelationParameter(Document,Relation),"operands",Current["items"],
            "current_observation",Current,"definition_observation",Definition);
    }

    object IdentitySketch(IModelDoc2 Document,IFeature Feature,ISketch Sketch)
    {
        var Segments=new List<object>();
        foreach(var Segment in Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()) {
            var Line=Segment as ISketchLine;
            Segments.Add(Row("entity",IdentityEntity(Document,Segment),
                "start",Line==null?null:IdentityEntity(Document,Line.IGetStartPoint2()),
                "end",Line==null?null:IdentityEntity(Document,Line.IGetEndPoint2()),
                "endpoint_status",Line==null?"unsupported_segment_kind":"observed"));
        }
        return Row("owner",Feature.Name,"owner_reference",IdentityRef(Document,Feature),
            "owner_scope",IdentityOwner(Document,()=>Sketch,"ISketch/QueryInterface:IFeature")["owner_scope"],
            "points",Array(Sketch.GetSketchPoints2()).Select(Point=>IdentityEntity(Document,Point)).ToArray(),
            "segments",Segments,
            "relations",Array(Sketch.RelationManager.GetRelations(0)).Cast<ISketchRelation>().Select(Relation=>
                IdentityRelation(Document,Relation)).ToArray(),
            "contours",Array(Sketch.GetSketchContours()).Cast<ISketchContour>().Select(Contour=>IdentityContour(Document,Contour)).ToArray(),
            "regions",Array(Sketch.GetSketchRegions()).Cast<ISketchRegion>().Select(Region=>IdentityRegion(Document,Region)).ToArray(),
            "archive_handle_correspondence","not_established",
            "origin_and_extended_handles","deferred");
    }

    object IdentityParameter(IModelDoc2 Document,IDimension Dimension)
    {
        return Dimension==null?Row("status","no_native_dimension"):
            Row("status","observed","name",Dimension.Name,"full_name",Dimension.FullName,
                "driven_state",Dimension.DrivenState,"reference",IdentityRef(Document,Dimension));
    }

    object IdentityRelationParameter(IModelDoc2 Document,ISketchRelation Relation)
    {
        var Display=Relation.GetDisplayDimension() as IDisplayDimension;
        return Display==null?Row("status","no_display_dimension"):
            IdentityParameter(Document,Display.GetDimension2(0));
    }

    object IdentityContour(IModelDoc2 Document,ISketchContour Contour)
    {
        var Owner=IdentityOwner(Document,()=>Contour.Sketch,"ISketchContour.Sketch/QueryInterface:IFeature");
        return Row("kind","contour","reference",IdentityRef(Document,Contour),"sketch_reference",Owner["sketch_reference"],"owner_scope",Owner["owner_scope"],
            "closed",Contour.IsClosed(),"segments",Array(Contour.GetSketchSegments()).Select(Entity=>IdentityEntity(Document,Entity)).ToArray(),
            "edges",Array(Contour.GetEdges()).Select(Entity=>IdentityRef(Document,Entity)).ToArray());
    }

    object IdentityRegion(IModelDoc2 Document,ISketchRegion Region)
    {
        var Owner=IdentityOwner(Document,()=>Region.Sketch,"ISketchRegion.Sketch/QueryInterface:IFeature");
        return Row("kind","region","reference",IdentityRef(Document,Region),"sketch_reference",Owner["sketch_reference"],"owner_scope",Owner["owner_scope"],
            "edges",Array(Region.GetEdges()).Select(Entity=>IdentityRef(Document,Entity)).ToArray(),
            "archive_region_correspondence","not_established");
    }

    object IdentityProfile(IModelDoc2 Document,IExtrudeFeatureData2 Definition)
    {
        Check(Definition.AccessSelections(Document,null),"Sketch identity cannot access selected profile");
        try {
            var Selected=Array(Definition.Contours);
            Check(Selected.Length==Definition.GetContoursCount(),"Sketch identity selection census differs");
            return Row("status",Selected.Length==0?"no_explicit_contour_selection":"observed",
                "selections",Selected.Select(Entity=>Entity is ISketchRegion?IdentityRegion(Document,(ISketchRegion)Entity)
                    :Entity is ISketchContour?IdentityContour(Document,(ISketchContour)Entity)
                    :Row("kind","unsupported","reference",IdentityRef(Document,Entity))).ToArray());
        } finally { Definition.ReleaseSelectionAccess(); }
    }

    object IdentityDocument(IModelDoc2 Document)
    {
        var Sketches=new List<object>();
        var FeaturesRead=new List<object>();
        foreach(var Feature in Features(Document)) {
            var Sketch=Feature.GetSpecificFeature2() as ISketch;
            if(Sketch!=null) Sketches.Add(IdentitySketch(Document,Feature,Sketch));
            var Extrude=Feature.GetDefinition() as IExtrudeFeatureData2;
            FeaturesRead.Add(Row("name",Feature.Name,"type",Feature.GetTypeName2(),"reference",IdentityRef(Document,Feature),
                "parents",Array(Feature.GetParents()).Select(Parent=>IdentityRef(Document,Parent)).ToArray(),
                "selected_profile",Extrude==null?null:IdentityProfile(Document,Extrude),
                "parameters",Dimensions(Feature).Select(Dimension=>IdentityParameter(Document,Dimension)).ToArray(),
                "parameter_inventory_scope","display-backed native dimensions; non-displayed parameters not inventoried"));
        }
        return Row("schema","kit-sketch-identity/3","sketches",Sketches,"features",FeaturesRead,
            "document_scope","containing_result.source_sha256",
            "identity_basis","API IDs scoped by owning sketch and entity domain; persistent references only where returned",
            "persistent_reference_comparison","opaque tokens; byte equality and cross-save stability are not established",
            "native_to_archive_bijection",false,"native_acceptance","not_established");
    }
}
