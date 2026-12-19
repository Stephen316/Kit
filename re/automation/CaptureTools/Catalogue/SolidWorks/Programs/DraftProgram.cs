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
    static void CheckDraftProgram(Dictionary<string,object> Program)
    {
        var Seed=MapValue(Program["seed"]);var Operation=MapValue(Program["operation"]);
        var Profile=MapValue(Program["profile"]);var Selector=MapValue(Operation["selector"]);
        double Angle=NumberValue(Operation,"angle_deg");
        Check(TextValue(Seed,"kind")=="block" && NumberValue(Seed,"width_mm").Equals(40.0) && NumberValue(Seed,"depth_mm").Equals(20.0) && NumberValue(Seed,"height_mm").Equals(10.0),"Draft requires the written semantic seed");
        Check(Angle>=1 && Angle<=10 && NumberValue(Operation,"angle1_deg").Equals(Angle) && NumberValue(Operation,"angle2_deg").Equals(0.0),"Draft angle is outside the bounded domain");
        Check(TextValue(Operation,"effect")=="removes" && Operation["inward"] is bool && (bool)Operation["inward"]
            && Operation["tangent_propagation"] is bool && !(bool)Operation["tangent_propagation"]
            && Operation["flip_direction"] is bool && (bool)Operation["flip_direction"]
            && Operation["allow_reduced_angle"] is bool && !(bool)Operation["allow_reduced_angle"] && Operation["thin"]==null,"Unsupported neutral draft options");
        Check(TextValue(Profile,"kind")=="rectangle" && TextValue(Profile,"support")=="plane" && NumberValue(Profile,"width_mm").Equals(40.0) && NumberValue(Profile,"height_mm").Equals(20.0)
            && Array(Profile["origin_mm"]).Select(Convert.ToDouble).SequenceEqual(new[]{0.0,0.0,0.0}),"Draft seed profile differs");
        Check(TextValue(Selector,"kind")=="seed_bottom_and_four_sides" && TextValue(Selector,"seed_owner")=="SeedFeature" && Selector.Count==2
            && TextValue(MapValue(Operation["end"]),"kind")=="neutral_plane","Unsupported neutral draft selector");
    }

    void DraftProgram(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        CheckDraftProgram(Program);
        var Bodies=Array((NativeCast<IPartDoc>(Document)).GetBodies2(0,false)).Cast<IBody2>().ToArray();Check(Bodies.Length==1,"Draft requires one generated seed body");Bodies[0].Name="SeedBody";
        var SeedProfile=Features(Document).Single(Found=>Found.Name=="SeedProfile");var Seed=Features(Document).Single(Found=>Found.Name=="SeedFeature");
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="width_mm").Name="seed_width_mm";
        Dimensions(SeedProfile).Single(Dimension=>Dimension.Name=="height_mm").Name="seed_depth_mm";
        Dimensions(Seed).Single(Dimension=>Dimension.Name=="depth_mm").Name="seed_height_mm";
        var Faces=DraftSourceFaces(Document);Document.ClearSelection2(true);
        for(int Index=0;Index<Faces.Length;Index++) {
            var Selection=(NativeCast<ISelectionMgr>(Document.SelectionManager)).CreateSelectData();Selection.Mark=Index==0?1:2;
            Check((NativeCast<IEntity>(Faces[Index])).Select4(Index!=0,Selection),"Select exact neutral plane and four drafted side faces");
        }
        double Angle=Radians(MapValue(Program["operation"]),"angle_deg");
        var Feature=NativeAs<IFeature>(Document.FeatureManager.InsertMultiFaceDraft(Angle,true,false,0,false,false));
        Check(Feature!=null && Feature.GetTypeName2()=="Draft" && Feature.GetDefinition() is IDraftFeatureData2,"Create typed neutral plane draft");
        Feature.Name="RecipeFeature";
        EditDefinition<IDraftFeatureData2>(Document,Feature,"Bind typed neutral draft source faces",
            (Data,Doc,Component)=>Data.AccessSelections(Doc,Component),Data=>Data.ReleaseSelectionAccess(),
            Data=>{ Data.Angle=Angle; Data.ReverseDirection=true; Data.FacePropagation=0; Data.AllowReducedAngle=false; },Data=>new object[]{Data.Angle,Data.ReverseDirection,Data.FacePropagation,Data.AllowReducedAngle},new object[]{Angle,true,0,false});
    }

    object DraftReading(IModelDoc2 Document,IDraftFeatureData2 Draft)
    {
        Check(Draft.AccessSelections(Document,null),"Access neutral draft face references");
        try {
            var Seed=Features(Document).Single(Found=>Found.Name=="SeedFeature");var Neutral=NativeAs<IFace2>(Draft.NeutralPlane);
            Check(Neutral!=null,"Neutral draft must reference the actual bottom seed face");
            var Faces=Array(Draft.FacesToDraft).Cast<IFace2>().ToArray();
            return Row("kind","draft_neutral","draft_type",Draft.Type,"angle_rad",Draft.Angle,
                "reverse_direction",Draft.ReverseDirection,"face_propagation",Draft.FacePropagation,"allow_reduced_angle",Draft.AllowReducedAngle,
                "faces_to_draft_count",Draft.GetFacesToDraftCount(),"parting_line_count",Draft.GetPartingLinesCount(),"step_type",Draft.StepType,
                "neutral_face",DraftFaceWitness(Neutral,Seed),"draft_faces",Faces.Select(Face=>DraftFaceWitness(Face,Seed)).ToArray());
        } finally { Draft.ReleaseSelectionAccess(); }
    }
}
