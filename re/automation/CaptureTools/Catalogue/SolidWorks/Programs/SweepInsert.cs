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
    void SelectSweepSources(IModelDoc2 Document,IFeature Profile,IFeature Path,string Call)
    {
        Document.ClearSelection2(true);
        var Manager=NativeCast<ISelectionMgr>(Document.SelectionManager);
        Check(Document.Extension.SelectByID2(Profile.Name,"SKETCH",0,0,0,false,1,null,0)
            && Document.Extension.SelectByID2(Path.Name,"SKETCH",0,0,0,true,4,null,0)
            && Manager.GetSelectedObjectCount2(-1)==2 && Manager.GetSelectedObjectMark(1)==1
            && Manager.GetSelectedObjectMark(2)==4,"Sweep profile/path marks differ: "+Call);
    }

    int[] SweepSourceEqualities(object Source,IFeature Feature)
    {
        var Sketch=NativeCast<ISketch>(Feature.GetSpecificFeature2());
        return new[]{app.IsSame(Source,Feature),app.IsSame(Source,Sketch)}
            .Concat(Array(Sketch.GetSketchSegments()).Select(Segment=>app.IsSame(Source,Segment))).ToArray();
    }

    Dictionary<string,object> SweepDefinitionReading(ISweepFeatureData Data,IFeature Profile,IFeature Path,bool Cut)
    {
        object ProfileSource=Data.Profile, PathSource=Data.Path;
        var PathItems=PathSource is System.Array?Array(PathSource):new[]{PathSource};
        var Read=Row("circular_profile",Data.CircularProfile,"thin",Data.IsThinFeature(),
            "twist_type",Data.TwistControlType,"twist_angle",Data.GetTwistAngle(),
            "profile_equalities",ProfileSource==null?new int[0]:SweepSourceEqualities(ProfileSource,Profile),
            "path_equalities",PathItems.Where(Item=>Item!=null).Select(Item=>SweepSourceEqualities(Item,Path)).ToArray());
        if(Cut) Read["cut_option"]=Data.GetCutSweepOption();
        if(Data.IsThinFeature()) {
            Read["thin_type"]=Data.ThinWallType;
            Read["thickness_m"]=Data.GetWallThickness(true);
        }
        return Read;
    }

    void InsertSketchSweep(IModelDoc2 Document,IFeature Profile,IFeature Path,string Name,bool Cut,double Thickness)
    {
        const int Follow=(int)swTwistControlType_e.swTwistControlFollowPath;
        const int NoTangency=(int)swTangencyType_e.swTangencyNone;
        const int OneDirection=(int)swThinWallType_e.swThinWallOneDirection;
        const int PathDirection=(int)swSweepDirection_e.swSweepDirection1;
        bool Thin=Thickness>0;
        var Manager=Document.FeatureManager;
        string Method=Thin?"IFeatureManager.CreateFeature":Cut?"IFeatureManager.InsertCutSwept5":"IFeatureManager.InsertProtrusionSwept4";
        object[] Args=Thin?new object[]{(int)swFeatureNameID_e.swFmSweep,true,OneDirection,true,Thickness,Follow,false,false}
            :Cut?new object[]{false,false,Follow,false,false,NoTangency,NoTangency,false,0,0,OneDirection,0,false,true,0,false,false,false,false,false,0,PathDirection}
            :new object[]{false,false,Follow,false,false,NoTangency,NoTangency,false,0,0,OneDirection,0,false,false,true,0,false,false,0,PathDirection};
        string Call=ProgramCall(Method,Thin?"typed thin boss (ThinFeature, ThinWallType, forward thickness)":
            Cut?"selected sketch cut; no end-face alignment":"selected sketch boss",Args,Profile.Name,1,Path.Name,4);
        SelectSweepSources(Document,Profile,Path,Call);
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        IFeature Added;
        if(Thin) {
            var Definition=Manager.CreateDefinition((int)swFeatureNameID_e.swFmSweep) as ISweepFeatureData;
            Check(Definition!=null,"Create thin sweep definition: "+Call);
            Definition.CircularProfile=false; Definition.Merge=false;
            Definition.TwistControlType=Follow;
            Definition.ThinFeature=true; Definition.ThinWallType=OneDirection;
            Definition.SetWallThickness(true,Thickness);
            Added=Manager.CreateFeature(Definition) as IFeature;
        } else if(Cut) Added=Manager.InsertCutSwept5(false,false,Follow,false,false,NoTangency,NoTangency,
            false,0,0,OneDirection,0,false,true,0,false,false,false,false,false,0,PathDirection);
        else Added=Manager.InsertProtrusionSwept4(false,false,Follow,false,false,NoTangency,NoTangency,
            false,0,0,OneDirection,0,false,false,true,0,false,false,0,PathDirection);
        var NewTypes=Features(Document).Where(Feature=>!Before.Contains(Feature.Name)).Select(Feature=>Feature.GetTypeName2()).ToArray();
        Check(Added!=null,"Sweep insert returned null, new types "+string.Join(",",NewTypes)+": "+Call);
        var Data=Added.GetDefinition() as ISweepFeatureData;
        Check(Added.GetTypeName2()==(Cut?"SweepCut":"Sweep") && Data!=null,
            "Sweep returned type "+Added.GetTypeName2()+", new types "+string.Join(",",NewTypes)+": "+Call);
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
        Added.Name=Name; Document.ClearSelection2(true); Rebuild(Document);
    }
}
