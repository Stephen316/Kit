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
    Feature CutRevolveProgram(IModelDoc2 Document,IFeature Profile,Dictionary<string,object> Operation,bool Reverse)
    {
        const int OneDirection=0;
        const int AxisMark=4;
        const int StockMark=1;
        var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
        var Axis=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()
            .Single(Segment=>Segment.ConstructionGeometry && Segment is ISketchLine);
        var Stock=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
        var Manager=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var AxisSelection=Manager.CreateSelectData();
        AxisSelection.Mark=AxisMark;
        Check(Axis.Select4(true,AxisSelection),"Select typed revolution cut axis");
        var StockSelection=Manager.CreateSelectData();
        StockSelection.Mark=StockMark;
        Check(Stock.Select2(true,StockSelection),"Select the sole typed revolution cut stock");
        Check(Manager.GetSelectedObjectCount2(-1)==3 &&
            Manager.GetSelectedObjectCount2(0)==1 &&
            Manager.GetSelectedObjectCount2(AxisMark)==1 &&
            Manager.GetSelectedObjectCount2(StockMark)==1,"Confirm typed revolution cut selections");
        return Document.FeatureManager.FeatureRevolveCut2(
            Radians(Operation,"angle1_deg"),Reverse,0,OneDirection,0,true,false,false,false,false);
    }

    void RevolveProgram(IModelDoc2 Document,IFeature Profile,Dictionary<string,object> Operation,bool Reverse)
    {
        var End=MapValue(Operation["end"]);
        string Ending=TextValue(End,"kind");
        var Thin=Operation["thin"]==null?null:MapValue(Operation["thin"]);
        bool Cut=TextValue(Operation,"effect")=="cut";
        // one direction thin walls grow toward the axis for the drawn open line, so outward walls take the opposite side
        Func<bool,Feature> Revolve=AsCut=>Document.FeatureManager.FeatureRevolve2(Ending!="two_direction",true,Thin!=null,
            AsCut,Reverse,false,Ending=="midplane"?6:0,0,
            Radians(Operation,"angle1_deg"),Radians(Operation,"angle2_deg"),false,false,0,0,
            Thin==null?0:TextValue(Thin,"side")=="midplane"?2:TextValue(Thin,"side")=="outward"?1:0,
            Thin==null?0:Millimetres(Thin,"thickness_mm"),0,TextValue(Operation,"effect")=="join",true,true);
        Document.ClearSelection2(true);
        Check(Profile.Select2(false,0),"Select typed revolution profile");
        Check(!Cut || (Thin==null && Ending=="blind" && NumberValue(Operation,"angle2_deg").Equals(0.0)),
            "Typed revolution cut requires a solid one-direction sweep");
        var Selection=RevolutionSelection(Document);
        var Feature=Cut?CutRevolveProgram(Document,Profile,Operation,Reverse):Revolve(false);
        if(Feature==null) {
            var Failure=new InvalidOperationException(Cut?"Create typed revolution cut with FeatureRevolveCut2":"Create typed revolution");
            string Probe=Json.Serialize(RevolutionProbe(Document,Profile,Selection,Cut?Revolve:null));
            Failure.Data["revolution_probe"]=Probe;
            Console.WriteLine("Revolution probe "+Probe);
            throw Failure;
        }
        Feature.Name=TextValue(Operation,"feature_name");
    }
}
