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
        bool Selected=Document.Extension.SelectByID2(Profile.Name,"SKETCH",0,0,0,false,1,null,0)
            && Document.Extension.SelectByID2(Path.Name,"SKETCH",0,0,0,true,4,null,0);
        Check(Selected && Manager.GetSelectedObjectCount2(-1)==2 && Manager.GetSelectedObjectMark(1)==1
            && Manager.GetSelectedObjectMark(2)==4,"Sweep profile/path marks differ: "+Call);
        VerifySweepPicks(Document,Manager,Profile,Path,Call);
    }

    void VerifySweepPicks(IModelDoc2 Document,ISelectionMgr Manager,IFeature Profile,IFeature Path,string Call)
    {
        var Profiles=new List<object>();
        var Paths=new List<object>();
        object First=Manager.GetSelectedObject6(1,1), Second=Manager.GetSelectedObject6(1,4);
        var ProfileMatches=SweepSourceEqualities(First,Profile,Profiles);
        var PathMatches=SweepSourceEqualities(Second,Path,Paths);
        if(ProfileMatches.Contains(1) && PathMatches.Contains(1)) return;
        Check(false,
            "Sweep selected objects differ: "+Json.Serialize(Row(
                "profile_match",ProfileMatches.Contains(1),"path_match",PathMatches.Contains(1),
                "profile_mark_1",Profiles,"path_mark_4",Paths,
                "profile_controls",SweepPickControls(Document,First,Profile,Path),
                "path_controls",SweepPickControls(Document,Second,Path,Profile)))+" "+Call);
    }

    Dictionary<string,object> SweepPickControls(IModelDoc2 Document,object Selected,IFeature Expected,IFeature Other)
    {
        var Evidence=new Dictionary<string,object>();
        if(Selected==null) return Evidence;
        try {
            Evidence["self"]=app.IsSame(Selected,Selected);
            Evidence["expected_self"]=app.IsSame(Expected,Expected);
            Evidence["other"]=app.IsSame(Selected,Other);
            var Extension=Document.Extension;
            var Pick=Extension.GetPersistReference3(Selected) as byte[];
            var Target=Extension.GetPersistReference3(Expected) as byte[];
            var Control=Extension.GetPersistReference3(Other) as byte[];
            if(Pick==null || Pick.Length==0 || Target==null || Target.Length==0 || Control==null || Control.Length==0) {
                Evidence["missing_reference"]=true;
                return Evidence;
            }
            Evidence["persistent_expected"]=Extension.IsSamePersistentID(Pick,Target);
            Evidence["persistent_other"]=Extension.IsSamePersistentID(Pick,Control);
            foreach(var Pair in new[]{new{Key="selected",Bytes=Pick},new{Key="expected",Bytes=Target}}) {
                int Status;
                var Resolved=Extension.GetObjectByPersistReference3(Pair.Bytes,out Status);
                var Feature=Resolved as IFeature;
                Evidence[Pair.Key]=Row("status",Status,"type",Resolved==null?null:Resolved.GetType().FullName,
                    "feature_id",Feature==null?(int?)null:Feature.GetID());
            }
        } catch(Exception Error) {
            Evidence["error"]=Error.GetType().Name;
            Evidence["hresult"]=Error.HResult;
        }
        return Evidence;
    }

    int[] SweepSourceEqualities(object Source,IFeature Feature,List<object> Evidence)
    {
        if(Source==null) return new int[0];
        var Sketch=NativeCast<ISketch>(Feature.GetSpecificFeature2());
        int FeatureEquality=app.IsSame(Source,Feature), SketchEquality=app.IsSame(Source,Sketch);
        var Matches=new List<int>{FeatureEquality,SketchEquality};
        IFeature SourceFeature=Source as IFeature;
        if(Source is ISketchSegment) SourceFeature=(Source as ISketchSegment).GetSketch() as IFeature;
        if(Source is ISketchContour) SourceFeature=(Source as ISketchContour).Sketch as IFeature;
        if(Source is ISketchRegion) SourceFeature=(Source as ISketchRegion).Sketch as IFeature;

        int? SourceId=SourceFeature==null?(int?)null:SourceFeature.GetID();
        int FeatureId=Feature.GetID();
        if(SourceId.HasValue) Matches.Add(SourceId.Value==FeatureId?(int)swObjectEquality.swObjectSame:(int)swObjectEquality.swObjectNotSame);
        var Edge=Source as IEdge;
        object SourceCurve=Edge==null?Source:Edge.GetCurve();
        var Segments=new List<int>();
        var Curves=new List<int?>();
        foreach(var Segment in Array(Sketch.GetSketchSegments())) {
            int Same=app.IsSame(Source,Segment);
            int? Curve=Same==(int)swObjectEquality.swObjectSame || SourceCurve==null?null:(int?)app.IsSame(SourceCurve,NativeCast<ISketchSegment>(Segment).GetCurve());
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
        if(Source is ISketchContour) Types.Add("ISketchContour");
        if(Source is ISketchRegion) Types.Add("ISketchRegion");
        if(Source is IFace2) Types.Add("IFace2");
        Evidence.Add(Row("type",Source.GetType().FullName,"interfaces",Types,"feature_equality",FeatureEquality,"sketch_equality",SketchEquality,"source_feature_id",SourceId,"expected_feature_id",FeatureId,"segments",Segments,"curves",Curves));
        bool Direct=FeatureEquality==1 || SketchEquality==1 || Segments.Contains(1) || Curves.Contains(1);
        return Direct && Segments.Count==1 && Curves.Count==1 && (Curves[0]==null)==(Segments[0]==1)
            && (!SourceId.HasValue || SourceId.Value==FeatureId)
            ?Matches.ToArray():new int[0];
    }

    int[][] SweepSourceReadings(object Source,IFeature Feature,ISelectionMgr Selection,int Mark,List<object> Checks)
    {
        var Items=Source is System.Array?Array(Source):new[]{Source};
        var DefinitionChecks=new List<object>(); var MarkedChecks=new List<object>();
        var Definition=Items.Select(Item=>SweepSourceEqualities(Item,Feature,DefinitionChecks)).ToArray();
        var Marked=Enumerable.Range(1,Selection.GetSelectedObjectCount2(Mark))
            .Select(Index=>SweepSourceEqualities(Selection.GetSelectedObject6(Index,Mark),Feature,MarkedChecks)).ToArray();
        bool DefinitionMatches=Definition.Length==1 && Definition.All(Matches=>Matches.Contains(1));
        bool MarkedMatches=Marked.Length==1 && Marked.All(Matches=>Matches.Contains(1));
        Checks.Add(Row("definition",DefinitionChecks,"definition_equalities",Definition,
            "marked",MarkedChecks,"marked_equalities",Marked,"mark",Mark,
            "identity_source",DefinitionMatches && MarkedMatches?"definition":"unmatched"));
        return DefinitionMatches && MarkedMatches?Definition:new int[0][];
    }

    Dictionary<string,object> SweepDefinitionReading(IModelDoc2 Document,IFeature Owner,IFeature Profile,IFeature Path,bool Cut,
        bool Surface=false,Action<Dictionary<string,object>> Extra=null)
    {
        Document.ClearSelection2(true);
        Check(Profile.GetID()!=Path.GetID(),"Sweep profile and path share an owner");
        var Data=Owner.GetDefinition() as ISweepFeatureData;
        Check(Data!=null && Data.AccessSelections(Document,null),"Access sweep source selections");
        try {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            var ProfileChecks=new List<object>(); var PathChecks=new List<object>();
            var ProfileMatches=SweepSourceReadings(Data.Profile,Profile,Selection,1,ProfileChecks);
            var PathMatches=SweepSourceReadings(Data.Path,Path,Selection,4,PathChecks);
            var Read=Row("circular_profile",Data.CircularProfile,
                "twist_type",(int)Data.TwistControlType,"twist_angle",Data.GetTwistAngle(),
                "profile_equalities",ProfileMatches.Length>0 && ProfileMatches.All(Matches=>Matches.Contains(1))
                    ?ProfileMatches.SelectMany(Matches=>Matches).ToArray():new int[0],
                "path_equalities",PathMatches,"profile_checks",ProfileChecks,"path_checks",PathChecks);
            if(Cut) Read["cut_option"]=Data.GetCutSweepOption();
            if(!Surface) {
                Read["thin"]=Data.IsThinFeature();
                if(Data.IsThinFeature()) {
                    Read["thin_type"]=(int)Data.ThinWallType;
                    Read["thickness_m"]=Data.GetWallThickness(true);
                }
            }
            if(Extra!=null) Extra(Read);
            return Read;
        } finally { Data.ReleaseSelectionAccess(); }
    }

    void InsertSketchSweep(IModelDoc2 Document,IFeature Profile,IFeature Path,string Name,bool Cut,double Thickness)
    {
        const int Follow=(int)swTwistControlType_e.swTwistControlFollowPath;
        const int NoTangency=(int)swTangencyType_e.swTangencyNone;
        const int OneDirection=(int)swThinWallType_e.swThinWallOneDirection;
        bool Thin=Thickness>0;
        var Manager=Document.FeatureManager;
        int DefinitionId=(int)(Cut?swFeatureNameID_e.swFmSweepCut:swFeatureNameID_e.swFmSweep);
        bool Merge=!Cut && Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Length==0;
        string Call=ProgramCall("IFeatureManager.CreateFeature","selected sketch sweep",
            DefinitionId,Thin,Thickness,Follow,OneDirection,Merge,Profile.Name,1,Path.Name,4);
        var Before=new HashSet<string>(Features(Document).Select(Feature=>Feature.Name));
        SelectSweepSources(Document,Profile,Path,Call);
        var Definition=Manager.CreateDefinition(DefinitionId) as ISweepFeatureData;
        Check(Definition!=null,"Create sweep definition: "+Call);
        Definition.CircularProfile=false;
        Definition.TangentPropagation=false;
        Definition.AlignWithEndFaces=false;
        Definition.TwistControlType=(short)Follow;
        Definition.PathAlignmentType=NoTangency;
        Definition.MaintainTangency=false;
        Definition.AdvancedSmoothing=false;
        Definition.StartTangencyType=(short)NoTangency;
        Definition.EndTangencyType=(short)NoTangency;
        Definition.ThinFeature=Thin;
        if(Thin) {
            Definition.SetWallThickness(true,Thickness);
            Definition.ThinWallType=(short)OneDirection;
        }
        Definition.FeatureScope=true;
        Definition.AutoSelect=true;
        Definition.MergeSmoothFaces=true;
        if(!Cut) Definition.Merge=Merge;
        IFeature Added=Manager.CreateFeature(Definition);
        var NewTypes=Features(Document).Where(Feature=>!Before.Contains(Feature.Name)).Select(Feature=>Feature.GetTypeName2()).ToArray();
        Check(Added!=null,"Sweep insert returned null, new types "+string.Join(",",NewTypes)+": "+Call);
        Check(Added.GetTypeName2()==(Cut?"SweepCut":"Sweep"),
            "Sweep returned type "+Added.GetTypeName2()+", new types "+string.Join(",",NewTypes)+": "+Call);
        Added.Name=Name;
        Document.ClearSelection2(true);
        Rebuild(Document);
        var Read=SweepDefinitionReading(Document,Added,Profile,Path,Cut);
        var PathMatches=(int[][])Read["path_equalities"];
        Check(!(bool)Read["circular_profile"] && (bool)Read["thin"]==Thin && (int)Read["twist_type"]==Follow
            && Math.Abs((double)Read["twist_angle"])<1e-8 && ((int[])Read["profile_equalities"]).Contains(1)
            && PathMatches.Length==1 && PathMatches.All(Matches=>Matches.Contains(1))
            && (!Cut || (int)Read["cut_option"]==(int)swCutSweepOption_e.swProfileSweep)
            && (!Thin || (int)Read["thin_type"]==OneDirection && Math.Abs((double)Read["thickness_m"]-Thickness)<1e-8),
            "Sweep native sources or mode differ "+Json.Serialize(Read)+": "+Call);
    }
}
