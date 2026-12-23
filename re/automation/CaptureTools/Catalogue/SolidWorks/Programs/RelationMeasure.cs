// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    Dictionary<string,object> RelationMeasure(IModelDoc2 Document,string Label)
    {
        var Reading=Measure(Document,Label,false);
        Reading["surface_body_count"]=Array(NativeCast<IPartDoc>(Document).GetBodies2(1,false)).Length;
        var Bodies=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().ToArray();
        var Bounds=new List<double>();
        if(Bodies.Length>0) {
            Check(Bodies.Length==1,"Normal relation seed must have one body");
            for(int Index=0;Index<6;Index++) {
                var Direction=new double[3]; Direction[Index%3]=Index<3?-1:1;
                double X,Y,Z;
                Check(Bodies[0].GetExtremePoint(Direction[0],Direction[1],Direction[2],out X,out Y,out Z),"Measure relation seed bounds");
                Bounds.Add(new[]{X,Y,Z}[Index%3]*1000);
            }
        }
        Reading["bounds_mm"]=Bounds;
        var Tree=new List<object>(); var Sketches=new List<object>();
        foreach(var Feature in Features(Document)) {
            bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            Tree.Add(Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),
                "error_code",Error,"warning",Warning,"parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray(),
                "dimensions",Dimensions(Feature).Select(Dimension=>Row("name",Dimension.Name,"full_name",Dimension.FullName,
                "driven_state",Dimension.DrivenState,"system_value",Dimension.SystemValue)).ToArray()));
            if(Feature.GetTypeName2()!="ProfileFeature" && Feature.GetTypeName2()!="3DProfileFeature") continue;
            var Sketch=NativeCast<ISketch>(Feature.GetSpecificFeature2()); int SupportType=0;
            var Support=Sketch.Is3D()?null:NativeAs<IFeature>(Sketch.GetReferenceEntity(ref SupportType));
            Sketches.Add(Row("name",Feature.Name,"is_3d",Sketch.Is3D(),"support_type",SupportType,"support_name",Support==null?null:Support.Name,
                "invalid_relation_counts",new[]{1,2,6}.Select(Filter=>Sketch.RelationManager.GetRelationsCount(Filter)).ToArray(),
                "constraint_status",Sketch.GetConstrainedStatus(),"fully_defined",Sketch.GetConstrainedStatus()==3,
                "entities",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray(),
                "points",Array(Sketch.GetSketchPoints2()).Select(RelationEntity).ToArray(),
                "relations",Array(Sketch.RelationManager.GetRelations(0)).Cast<ISketchRelation>().Select(Relation=> {
                    var Type=Relation.GetRelationType(); var Types=Relation.GetEntitiesType(); var Current=Relation.GetEntities();
                    var Result=Row("type",Type,"entity_types",Types,"entities",RelationEntities(Relation,Current,Types));
                    if(Array(Current).Any(Entity=>Entity==null))
                        Result["definition_entities"]=Array(Relation.GetDefinitionEntities2()).Select(Entity=>Entity==null?null:RelationEntity(Entity)).ToArray();
                    Result["owner_observations"]=RelationOwnerObservations(Document,Relation,Current);
                    return Result;
                }).ToArray()));
        }
        Reading["feature_tree"]=Tree; Reading["sketches"]=Sketches; Reading["parameter_bindings"]=new Dictionary<string,object>();
        return Reading;
    }

    object RelationOwnerObservations(IModelDoc2 Document,ISketchRelation Relation,object Current)
    {
        return Row("schema","kit-sketch-relation-owner-observations/1",
            "current_observation",IdentityOperands(Document,()=>Current,"GetEntities"),
            "definition_observation",IdentityOperands(Document,()=>Relation.GetDefinitionEntities2(),"GetDefinitionEntities2"));
    }

    object[] RelationEntities(ISketchRelation Relation,object Current,object EntityTypes)
    {
        var Types=Array(EntityTypes);
        return Array(Current).Select((Entity,Index)=> {
            if(Entity==null) return null;
            try { return RelationEntity(Entity); }
            catch(Exception Error) {
                throw new InvalidOperationException("Relation operand measurement failed: relation_type="+Relation.GetRelationType()+
                    ", operand_index="+Index+", entity_type="+(Index<Types.Length?Convert.ToString(Types[Index]):"unavailable"),Error);
            }
        }).ToArray();
    }
}
