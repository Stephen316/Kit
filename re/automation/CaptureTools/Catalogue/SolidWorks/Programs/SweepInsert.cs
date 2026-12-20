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
using SolidWorks.Interop.swconst;

public sealed partial class SolidWorksCapture
{
    void SelectSweepSources(IModelDoc2 Document,IFeature Profile,IFeature Path,bool Cut,string Call)
    {
        Document.ClearSelection2(true);
        var Manager=NativeCast<ISelectionMgr>(Document.SelectionManager);
        bool Selected=Cut
            ? Profile.Select2(false,1) && Path.Select2(true,4)
            : Document.Extension.SelectByID2(Profile.Name,"SKETCH",0,0,0,false,1,null,0)
                && Document.Extension.SelectByID2(Path.Name,"SKETCH",0,0,0,true,4,null,0);
        Check(Selected && Manager.GetSelectedObjectCount2(-1)==2 && Manager.GetSelectedObjectMark(1)==1
            && Manager.GetSelectedObjectMark(2)==4,"Sweep profile/path marks differ: "+Call);
    }

    int[] SweepSourceEqualities(object Source,IFeature Feature,List<object> Evidence)
    {
        var Sketch=NativeCast<ISketch>(Feature.GetSpecificFeature2());
        var Matches=new List<int>{app.IsSame(Source,Feature),app.IsSame(Source,Sketch)};
        var Segments=new List<int>();
        var Curves=new List<int?>();
        foreach(var Segment in Array(Sketch.GetSketchSegments())) {
            int Same=app.IsSame(Source,Segment);
            int? Curve=Same==(int)swObjectEquality.swObjectSame?null:(int?)app.IsSame(Source,NativeCast<ISketchSegment>(Segment).GetCurve());
            Segments.Add(Same);
            Curves.Add(Curve);
            Matches.Add(Curve??Same);
        }
        var Types=new List<string>();
        if(Source is IFeature) Types.Add("IFeature");
        if(Source is ISketch) Types.Add("ISketch");
        if(Source is ISketchSegment) Types.Add("ISketchSegment");
        if(Source is ICurve) Types.Add("ICurve");
        if(Source is IEdge) Types.Add("IEdge");
        Evidence.Add(Row("type",Source.GetType().FullName,"interfaces",Types,"segments",Segments,"curves",Curves));
        return Matches.ToArray();
    }

    Dictionary<string,object> SweepDefinitionReading(ISweepFeatureData Data,IFeature Profile,IFeature Path,bool Cut)
    {
        object ProfileSource=Data.Profile, PathSource=Data.Path;
        var PathItems=PathSource is System.Array?Array(PathSource):new[]{PathSource};
        var ProfileChecks=new List<object>(); var PathChecks=new List<object>();
        var Read=Row("circular_profile",Data.CircularProfile,"thin",Data.IsThinFeature(),
            "twist_type",(int)Data.TwistControlType,"twist_angle",Data.GetTwistAngle(),
            "profile_equalities",ProfileSource==null?new int[0]:SweepSourceEqualities(ProfileSource,Profile,ProfileChecks),
            "path_equalities",PathItems.Where(Item=>Item!=null).Select(Item=>SweepSourceEqualities(Item,Path,PathChecks)).ToArray(),
            "profile_checks",ProfileChecks,"path_checks",PathChecks);
        if(Cut) Read["cut_option"]=Data.GetCutSweepOption();
        if(Data.IsThinFeature()) {
            Read["thin_type"]=(int)Data.ThinWallType;
            Read["thickness_m"]=Data.GetWallThickness(true);
        }
        return Read;
    }

    void InsertSketchSweep(IModelDoc2 Document,IFeature Profile,IFeature Path,string Name,bool Cut,double Thickness)
    {
        const int Follow=(int)swTwistControlType_e.swTwistControlFollowPath;
        const int NoTangency=(int)swTangencyType_e.swTangencyNone;
        const int OneDirection=(int)swThinWallType_e.swThinWallOneDirection;
        bool Thin=Thickness>0;
        var Manager=Document.FeatureManager;
        const int PathDirection=(int)swSweepDirection_e.swSweepDirection1;
        const int BossDefinition=(int)swFeatureNameID_e.swFmSweep;
        string Call=Cut
            ? ProgramCall("IFeatureManager.InsertCutSwept5","object-selected sketch cut",Profile.Name,1,Path.Name,4,
                false,false,Follow,false,false,NoTangency,NoTangency,Thin,Thickness,0,OneDirection,0,
                false,true,0,false,false,false,false,false,0,PathDirection)
            : ProgramCall("IFeatureManager.CreateFeature","selected sketch sweep",
                BossDefinition,Thin,Thickness,Follow,OneDirection,Profile.Name,1,Path.Name,4);
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        SelectSweepSources(Document,Profile,Path,Cut,Call);
        IFeature Added;
        if(Cut) {
            Added=Manager.InsertCutSwept5(false,false,Follow,false,false,NoTangency,NoTangency,
                Thin,Thickness,0,OneDirection,0,false,true,0,false,false,false,false,false,0,PathDirection);
        } else {
            var Definition=Manager.CreateDefinition(BossDefinition) as ISweepFeatureData;
            Check(Definition!=null,"Create sweep definition: "+Call);
            Definition.CircularProfile=false;
            Definition.AlignWithEndFaces=false;
            Definition.TwistControlType=(short)Follow;
            Definition.StartTangencyType=(short)NoTangency;
            Definition.EndTangencyType=(short)NoTangency;
            Definition.ThinFeature=Thin;
            if(Thin) {
                Definition.ThinWallType=(short)OneDirection;
                Definition.SetWallThickness(true,Thickness);
            }
            Definition.FeatureScope=true;
            Definition.AutoSelect=true;
            Definition.Merge=false;
            Added=Manager.CreateFeature(Definition);
        }
        var NewTypes=Features(Document).Where(Feature=>!Before.Contains(Feature.Name)).Select(Feature=>Feature.GetTypeName2()).ToArray();
        Check(Added!=null,"Sweep insert returned null, new types "+string.Join(",",NewTypes)+": "+Call);
        Check(Added.GetTypeName2()==(Cut?"SweepCut":"Sweep"),
            "Sweep returned type "+Added.GetTypeName2()+", new types "+string.Join(",",NewTypes)+": "+Call);
        if(Cut) {
            Check(Added.GetDefinition() is ISweepFeatureData,"Read sweep cut definition: "+Call);
            Added.Name=Name;
            Document.ClearSelection2(true);
            Rebuild(Document);
        }
        var Data=Added.GetDefinition() as ISweepFeatureData;
        Check(Data!=null,"Read sweep definition: "+Call);
        Check(Data.AccessSelections(Document,null),"Access sweep definition: "+Call);
        try {
            var Read=SweepDefinitionReading(Data,Profile,Path,Cut);
            var PathMatches=(int[][])Read["path_equalities"];
            Check(!(bool)Read["circular_profile"] && (bool)Read["thin"]==Thin && (int)Read["twist_type"]==Follow
                && Math.Abs((double)Read["twist_angle"])<1e-8 && ((int[])Read["profile_equalities"]).Contains(1)
                && PathMatches.Length==1 && PathMatches[0].Contains(1)
                && (!Cut || (int)Read["cut_option"]==(int)swCutSweepOption_e.swProfileSweep)
                && (!Thin || (int)Read["thin_type"]==OneDirection && Math.Abs((double)Read["thickness_m"]-Thickness)<1e-8),
                "Sweep native sources or mode differ "+Json.Serialize(Read)+": "+Call);
        } finally { Data.ReleaseSelectionAccess(); }
        if(!Cut) { Added.Name=Name; Document.ClearSelection2(true); Rebuild(Document); }
    }
}
