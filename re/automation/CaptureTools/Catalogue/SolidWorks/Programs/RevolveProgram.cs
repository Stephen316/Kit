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
    void RevolveProgram(IModelDoc2 Document,IFeature Profile,Dictionary<string,object> Operation,bool Reverse)
    {
        var End=MapValue(Operation["end"]);
        string Ending=TextValue(End,"kind");
        var Thin=Operation["thin"]==null?null:MapValue(Operation["thin"]);
        bool Cut=TextValue(Operation,"effect")=="cut";
        Func<bool,Feature> Revolve=AsCut=>Document.FeatureManager.FeatureRevolve2(Ending!="two_direction",true,Thin!=null,
            AsCut,Reverse,false,Ending=="midplane"?6:0,0,
            Radians(Operation,"angle1_deg"),Radians(Operation,"angle2_deg"),false,false,0,0,
            Thin==null?0:TextValue(Thin,"side")=="midplane"?2:1,
            Thin==null?0:Millimetres(Thin,"thickness_mm"),0,TextValue(Operation,"effect")=="join",true,true);
        Document.ClearSelection2(true);
        Check(Profile.Select2(false,0),"Select typed revolution profile");
        var Sketch=(ISketch)Profile.GetSpecificFeature2();
        var Axis=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().Single(Segment=>Segment.ConstructionGeometry && Segment is ISketchLine);
        var AxisSelection=((ISelectionMgr)Document.SelectionManager).CreateSelectData();
        AxisSelection.Mark=4;
        Check(Axis.Select4(true,AxisSelection),"Select typed revolution axis");
        var Selection=RevolutionSelection(Document);
        var Feature=Revolve(Cut);
        if(Feature==null) {
            var Failure=new InvalidOperationException("Create typed revolution");
            string Probe=Json.Serialize(RevolutionProbe(Document,Profile,Selection,Cut?Revolve:null));
            Failure.Data["revolution_probe"]=Probe;
            Console.WriteLine("Revolution probe "+Probe);
            throw Failure;
        }
        Feature.Name=TextValue(Operation,"feature_name");
    }
}
