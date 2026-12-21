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
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

public sealed partial class SolidWorksCapture
{
    const short NetBlendGlobalInfluence=(short)swBoundaryBossCurveInfluenceType_e.swBoundaryBossCurve_GlobalInfluence;
    const short NetBlendInactiveThinType=(short)swThinWallType_e.swThinWallOneDirection;
    const double NetBlendInactiveLength=-1;
    static bool IsLoftPairProgram(Dictionary<string,object> Program)
    {
        object Value; return Program.TryGetValue("operation",out Value) && (TextValue(MapValue(Value),"kind")=="loft_pair" || TextValue(MapValue(Value),"kind")=="boundary_pair");
    }
    static void CheckLoftPairCase(Dictionary<string,object> Case)
    {
        var Options=MapValue(Case["options"]); var Program=MapValue(Options["program"]); var Profile=MapValue(Program["profile"]); var Op=MapValue(Program["operation"]);
        string Recipe=TextValue(Case,"recipe"); bool Boundary=Recipe=="boundary-boss" || Recipe=="boundary-cut"; string Method=Recipe=="loft-boss" || Recipe=="boundary-boss"?"boss":Recipe=="loft-cut" || Recipe=="boundary-cut"?"cut":Recipe=="loft-surface"?"surface":"";
        string Pin=Recipe=="boundary-boss"?"488b29db835a92600039978ba5e2f06f7b25b0b14588662e71cfead1ab95df91":Recipe=="boundary-cut"?"2b48ce1e4f14007cdfc72241c93f64efea00c3c2c310b3025c559aa600043e36":Method=="boss"?"0c646b6d3b2b6a298963ff56d653770154f1f42e678a27a4104969d54e6b2dc8":Method=="cut"?"fea660905eb7606746851c82ef05b1db2aaa7365e947019be5d5c6e5cc00232d":"51b8006556c54a027601f897824e328aef1b2663dc14d574d0abb00fef7d4f41";
        var Seed=Program["seed"] as Dictionary<string,object>;
        Check(Method!="" && MapValue(Case["parameters"]).Count==0 && Options.Count==4 && TextValue(Options,"basis")=="XY"
            && Options["direction"] is int && (int)Options["direction"]==1 && TextValue(Options,"variant")=="baseline"
            && Program.Keys.OrderBy(Key=>Key).SequenceEqual(new[]{"bindings","edits","operation","profile","recipe_sha256","schema","seed","variants"})
            && Program["schema"] is int && (int)Program["schema"]==1 && TextValue(Program,"recipe_sha256")==Pin
            && (Method=="cut" ? Seed!=null && Seed.Count==2 && TextValue(Seed,"kind")=="block" && TextValue(Seed,"source_sha256")=="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd" : Program["seed"]==null)
            && Profile.Count==2 && TextValue(Profile,"kind")=="loft_profiles" && TextValue(Profile,"recipe")==Recipe
            && Op.Count==4 && TextValue(Op,"kind")==(Boundary?"boundary_pair":"loft_pair") && TextValue(Op,"method")==Method
            && TextValue(Op,"effect")==(Method=="cut"?"removes":"none") && TextValue(Op,"feature_name")=="LoftFeature"
            && MapValue(Program["bindings"]).Count==0 && Array(Program["edits"]).Length==0 && Array(Program["variants"]).Length==0,"Invalid loft pair contract");
    }
    IFeature LoftSketch(IModelDoc2 Document,IFeature Plane,IFace2 Face,string Name,double Z,double X0,double Y0,double X1,double Y1,bool Line)
    {
        Document.ClearSelection2(true);
        if(Face!=null) ReferenceSelect(Document,Face,false,0);
        else if(Plane!=null) Check(Plane.Select2(false,0),"Select offset profile plane");
        else Check(Document.Extension.SelectByID2("Front Plane","PLANE",0,0,0,false,0,null,0),"Select base profile plane");
        Document.SketchManager.InsertSketch(true); var Sketch=Document.SketchManager.ActiveSketch as ISketch; Check(Sketch!=null,"Enter loft profile sketch");
        var A=Transform(new[]{X0*.001,Y0*.001,Z*.001},Sketch.ModelToSketchTransform); var B=Transform(new[]{X1*.001,Y1*.001,Z*.001},Sketch.ModelToSketchTransform);
        Check(Math.Abs(A[2])<1e-8 && Math.Abs(B[2])<1e-8,"Loft profile is not on selected plane");
        ISketchSegment[] Segments;
        if(Line) Segments=new[]{ExactLine(Document,A[0],A[1],B[0],B[1])};
        else Segments=Array(Document.SketchManager.CreateCornerRectangle(A[0],A[1],0,B[0],B[1],0)).Cast<ISketchSegment>().ToArray();
        Check(Segments.Length==(Line?1:4) && Segments.All(Item=>Item!=null),"Create loft profile geometry");
        foreach(var Segment in Segments) { if(Line) FixSegment(Document,Segment); else SketchRelation(Document,"sgFIXED",Segment); }
        return EndSketch(Document,Sketch,Name);
    }
    static IBoundaryBossFeatureData ReadBoundaryDefinition(IFeature Feature,List<string> Attempts)
    {
        foreach(var Reader in new Func<object>[]{Feature.GetDefinition,Feature.IGetDefinition}) {
            try {
                var Definition=Reader();
                var Data=Definition as IBoundaryBossFeatureData;
                if(Data!=null) return Data;
                Attempts.Add(Reader.Method.Name+": runtime_type="+(Definition==null?"null":Definition.GetType().FullName));
            } catch(COMException Error) {
                Attempts.Add(Reader.Method.Name+": "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            }
        }
        return null;
    }
    static KeyValuePair<string,Func<object>>[] BoundaryFeatureLookups(IPartDoc Part,int ID,string Name)
    {
        return new[]{
            new KeyValuePair<string,Func<object>>("IFeatureById",()=>Part.IFeatureById(ID)),
            new KeyValuePair<string,Func<object>>("FeatureById",()=>Part.FeatureById(ID)),
            new KeyValuePair<string,Func<object>>("IFeatureByName",()=>Part.IFeatureByName(Name)),
            new KeyValuePair<string,Func<object>>("FeatureByName",()=>Part.FeatureByName(Name))};
    }
    static IFeature SelectedBoundaryFeature(ISelectionMgr Selection,int Index)
    {
        var Selected=Selection.GetSelectedObject6(Index,-1);
        var Feature=Selected as IFeature;
        if(Feature!=null) return Feature;
        var Face=Selected as IFace2;
        if(Face==null) return null;
        try {
            Feature=Face.GetFeature() as IFeature;
            return Feature!=null && IsBoundaryFeature(Feature)?Feature:null;
        } catch(COMException) { return null; }
    }
    IBoundaryBossFeatureData BoundaryDefinition(IModelDoc2 Document,ref IFeature Feature,string Context,bool AllowUnavailable=false,List<string> Diagnostics=null)
    {
        if(Feature==null) {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            var Marks=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1)).Select(Index=>Selection.GetSelectedObjectMark(Index)).ToArray();
            throw new InvalidOperationException("Boundary insertion returned null; selection_marks="+Json.Serialize(Marks)+": "+Context);
        }
        bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
        string State="name="+Feature.Name+"; type="+Feature.GetTypeName2()+"; error="+Error+"; warning="+Warning+": "+Context;
        Check(Error==0,"Boundary feature has a native error; "+State);
        var Attempts=Diagnostics??new List<string>();
        var Data=ReadBoundaryDefinition(Feature,Attempts);
        if(Data!=null) return Data;

        int ID=Feature.GetID();
        string FeatureType=Feature.GetTypeName2();
        var Manager=NativeCast<ISelectionMgr>(Document.SelectionManager);
        int SelectedCount=0;
        try { SelectedCount=Manager.GetSelectedObjectCount2(-1); }
        catch(COMException SelectionError) {
            Attempts.Add("Existing selection count: "+SelectionError.Message+" (HRESULT="+SelectionError.ErrorCode+")");
        }
        for(int Index=1;Index<=SelectedCount;Index++) {
            try {
                var Selected=SelectedBoundaryFeature(Manager,Index);
                if(Selected==null || Selected.GetID()!=ID || Selected.GetTypeName2()!=FeatureType) continue;
                Attempts.Add("Existing selection: matched native feature identity");
                Data=ReadBoundaryDefinition(Selected,Attempts);
                if(Data!=null) { Feature=Selected; return Data; }
            } catch(COMException SelectionError) {
                Attempts.Add("Existing selection: "+SelectionError.Message+" (HRESULT="+SelectionError.ErrorCode+")");
            }
        }
        try {
            foreach(var Candidate in BoundaryFeatureHandles(Document)) {
                try {
                    if(Candidate.GetID()!=ID || Candidate.GetTypeName2()!=FeatureType || ReferenceEquals(Candidate,Feature)) continue;
                    Attempts.Add("Feature enumeration: matched native feature identity");
                    Data=ReadBoundaryDefinition(Candidate,Attempts);
                    if(Data!=null) { Feature=Candidate; return Data; }
                } catch(COMException LookupError) {
                    Attempts.Add("Feature enumeration candidate: "+LookupError.Message+" (HRESULT="+LookupError.ErrorCode+")");
                }
            }
        } catch(COMException LookupError) {
            Attempts.Add("Feature enumeration: "+LookupError.Message+" (HRESULT="+LookupError.ErrorCode+")");
        }
        var Part=NativeCast<IPartDoc>(Document);
        foreach(var Lookup in BoundaryFeatureLookups(Part,ID,Feature.Name)) {
            try {
                var Resolved=Lookup.Value() as IFeature;
                if(Resolved==null) {
                    Attempts.Add(Lookup.Key+": null or non-feature return");
                    continue;
                }
                if(Resolved.GetID()!=ID || Resolved.GetTypeName2()!=FeatureType) {
                    Attempts.Add(Lookup.Key+": returned a different native feature identity");
                    continue;
                }
                Attempts.Add(Lookup.Key+": matched native feature identity");
                Data=ReadBoundaryDefinition(Resolved,Attempts);
                if(Data!=null) { Feature=Resolved; return Data; }
            } catch(COMException LookupError) {
                Attempts.Add(Lookup.Key+": "+LookupError.Message+" (HRESULT="+LookupError.ErrorCode+")");
            }
        }
        var Original=Feature;
        foreach(var Select in new[]{
            new { Silent=false, Apply=(Func<bool>)(()=>Document.Extension.SelectByID2(Original.Name,"BODYFEATURE",0,0,0,false,0,null,0)) },
            new { Silent=false, Apply=(Func<bool>)(()=> {
                string SelectionType;
                string SelectionName=Original.GetNameForSelection(out SelectionType);
                return !String.IsNullOrEmpty(SelectionName) && !String.IsNullOrEmpty(SelectionType)
                    && Document.Extension.SelectByID2(SelectionName,SelectionType,0,0,0,false,0,null,0);
            }) },
            new { Silent=false, Apply=(Func<bool>)(()=>Original.Select2(false,0)) },
            new { Silent=true, Apply=(Func<bool>)(()=>Manager.AddSelectionListObject(Original,Manager.CreateSelectData())) }}) {
            if(Select.Silent) Manager.SuspendSelectionList();
            else Document.ClearSelection2(true);
            try {
                if(!Select.Apply() || Manager.GetSelectedObjectCount2(-1)!=1) {
                    Attempts.Add("Boundary reselection did not produce one selected object");
                    continue;
                }
                var Selected=SelectedBoundaryFeature(Manager,1);
                if(Selected==null) {
                    Attempts.Add("Boundary reselection returned no boundary feature or face owner");
                    continue;
                }
                if(Selected.GetID()!=ID || Selected.GetTypeName2()!=FeatureType) {
                    Attempts.Add("Boundary reselection returned a different native feature identity");
                    continue;
                }
                Data=ReadBoundaryDefinition(Selected,Attempts);
                if(Data!=null) { Feature=Selected; return Data; }
            } catch(COMException SelectionError) {
                Attempts.Add(SelectionError.Message+" (HRESULT="+SelectionError.ErrorCode+")");
            } finally {
                if(Select.Silent) Manager.ResumeSelectionList2(false);
                else Document.ClearSelection2(true);
            }
        }
        if(!AllowUnavailable) Check(Data!=null,"Boundary definition lacks IBoundaryBossFeatureData; attempts="+Json.Serialize(Attempts)+"; "+State);
        return Data;
    }
    static void CollectBoundaryTreeFeatures(ITreeControlItem Node,List<IFeature> Result)
    {
        for(var Item=Node;Item!=null;Item=Item.GetNext()) {
            if(Item.ObjectType==(int)swTreeControlItemType_e.swFeatureManagerItem_Feature) {
                var Feature=Item.Object as IFeature;
                if(Feature!=null && IsBoundaryFeature(Feature)) Result.Add(Feature);
            }
            CollectBoundaryTreeFeatures(Item.GetFirstChild(),Result);
        }
    }
    static IEnumerable<IFeature> BoundaryTreeFeatureHandles(IModelDoc2 Document)
    {
        var Result=new List<IFeature>();
        try {
            var Root=Document.FeatureManager.GetFeatureTreeRootItem2((int)swFeatMgrPane_e.swFeatMgrPaneBottom);
            if(Root!=null) CollectBoundaryTreeFeatures(Root.GetFirstChild(),Result);
        } catch(COMException) { }
        return Result;
    }
    static IEnumerable<IFeature> BoundaryFeatureHandles(IModelDoc2 Document)
    {
        IFeature LastAdded=null;
        try { LastAdded=Document.Extension.GetLastFeatureAdded(); }
        catch(COMException) { }
        var Enumerated=Features(Document).Concat(Array(Document.FeatureManager.GetFeatures(false)).Cast<IFeature>())
            .Concat(BoundaryTreeFeatureHandles(Document)).Concat(BoundaryReverseFeatureHandles(Document));
        return LastAdded==null?Enumerated:new[]{LastAdded}.Concat(Enumerated);
    }
    static IEnumerable<IFeature> BoundaryReverseFeatureHandles(IModelDoc2 Document)
    {
        var Result=new List<IFeature>();
        try {
            int Count=Document.GetFeatureCount();
            for(int Position=0;Position<Count;Position++) {
                var Feature=Document.IFeatureByPositionReverse(Position);
                if(Feature!=null && IsBoundaryFeature(Feature)) Result.Add(Feature);
            }
        } catch(COMException) { }
        return Result;
    }
    static IFeature[] BoundaryFeatureSnapshot(IModelDoc2 Document)
    {
        return BoundaryFeatureHandles(Document)
            .GroupBy(Item=>new { ID=Item.GetID(), Type=Item.GetTypeName2() })
            .Select(Group=>Group.First()).ToArray();
    }
    IFeature InsertBoundary(IModelDoc2 Document,short Type,IFeature[][] Directions,string Context,out IBoundaryBossFeatureData Data)
    {
        Check(Type>=0 && Type<=3,"Invalid boundary operation type: "+Type);
        Check(Directions.Length==2,"Boundary requires two direction sets");
        short PrimaryCount=checked((short)Directions[0].Length), SecondaryCount=checked((short)Directions[1].Length);
        string ExpectedType=Type==3?"NetBlendCut":"NetBlend";
        bool Solid=Type!=2;
        bool FeatureScope=Type==1 || Type==3;
        var Manager=Document.FeatureManager;
        var RequestedIDs=Directions.SelectMany(Profiles=>Profiles).Select(Profile=>Profile.GetID()).ToArray();
        var Before=new HashSet<int>(BoundaryFeatureSnapshot(Document).Select(Item=>Item.GetID()));
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        bool PriorContourSelection=Selection.EnableContourSelection;
        IFeature Returned;
        IFeature[] SelectedBoundaries;
        Dictionary<string,object>[] SelectionState;
        IFeature[] Added;
        try {
            SelectNetBlendProfiles(Document,Directions,!Solid);
            var Arguments=new object[]{Type,PrimaryCount,SecondaryCount,false,1,Solid,Solid,FeatureScope,FeatureScope,false,
                NetBlendInactiveLength,NetBlendInactiveLength,false,NetBlendInactiveThinType,false,false,NetBlendInactiveLength,false,NetBlendInactiveLength,false};
            Context=ProgramCall(Solid?"IFeatureManager.InsertNetBlend2":"IFeatureManager.InsertNetBlend",Context,
                Solid?Arguments.Concat(new object[]{false}).ToArray():Arguments);
            Returned=Solid
                ?Manager.InsertNetBlend2(Type,PrimaryCount,SecondaryCount,false,1,true,true,FeatureScope,FeatureScope,false,
                    NetBlendInactiveLength,NetBlendInactiveLength,false,NetBlendInactiveThinType,false,false,NetBlendInactiveLength,false,NetBlendInactiveLength,false,false)
                :Manager.InsertNetBlend(Type,PrimaryCount,SecondaryCount,false,1,false,false,FeatureScope,FeatureScope,false,
                    NetBlendInactiveLength,NetBlendInactiveLength,false,NetBlendInactiveThinType,false,false,NetBlendInactiveLength,false,NetBlendInactiveLength,false);
            var SelectionIndices=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1)).ToArray();
            SelectionState=SelectionIndices.Select(Index=>Row("mark",Selection.GetSelectedObjectMark(Index),
                "type",Selection.GetSelectedObjectType3(Index,-1))).ToArray();
            SelectedBoundaries=SelectionIndices.Select(Index=>SelectedBoundaryFeature(Selection,Index))
                .Where(Item=>Item!=null && IsBoundaryFeature(Item) && !Before.Contains(Item.GetID())).ToArray();
            Added=BoundaryFeatureSnapshot(Document).Where(Item=>!Before.Contains(Item.GetID())).ToArray();
            int? ReturnedID=Returned==null?(int?)null:Returned.GetID();
            var SelectedIDs=SelectedBoundaries.Select(Item=>Item.GetID()).Distinct().ToArray();
            var Boundaries=Added.Where(IsBoundaryFeature).ToArray();
            var AddedIDs=Boundaries.Select(Item=>Item.GetID()).Distinct().ToArray();
            string State=Context+"; expected_type="+ExpectedType+"; returned_id="+(ReturnedID.HasValue?ReturnedID.Value.ToString():"null")
                +"; selections="+Json.Serialize(SelectionState)
                +"; selected_ids="+Json.Serialize(SelectedIDs)
                +"; added_features="+Json.Serialize(Added.Select(Item=>Row("id",Item.GetID(),"name",Item.Name,"type",Item.GetTypeName2())).ToArray());
            Check(AddedIDs.Length<=1 && Boundaries.All(Item=>Item.GetTypeName2()==ExpectedType),"Boundary insertion created unexpected boundaries: "+State);
            Check(!ReturnedID.HasValue || (Returned.GetTypeName2()==ExpectedType && !Before.Contains(ReturnedID.Value)
                && AddedIDs.All(AddedID=>AddedID==ReturnedID.Value)),
                "Boundary insertion returned a different feature: "+State);
            Check(SelectedIDs.Length<=1 && SelectedBoundaries.All(Item=>Item.GetTypeName2()==ExpectedType)
                && (SelectedIDs.Length==0 || AddedIDs.All(AddedID=>AddedID==SelectedIDs[0])),
                "Boundary insertion selected a different feature: "+State);
            var Candidates=SelectedBoundaries.Concat(Boundaries).Concat(Returned==null?new IFeature[0]:new IFeature[]{Returned}).ToArray();
            var InsertionIDs=Candidates.Select(Item=>Item.GetID()).Distinct().ToArray();
            Check(InsertionIDs.Length<=1,"Boundary insertion reported conflicting new feature identities: "+State);
            if(Returned==null && InsertionIDs.Length==1) {
                var ImmediateAttempts=new List<string>();
                foreach(var Candidate in Candidates) {
                    bool Warning=false;
                    if(Candidate.GetErrorCode2(out Warning)!=0) continue;
                    Data=ReadBoundaryDefinition(Candidate,ImmediateAttempts);
                    if(Data!=null) {
                        Document.ClearSelection2(true);
                        return Candidate;
                    }
                }
                State+="; immediate_definition_attempts="+Json.Serialize(ImmediateAttempts);
            }
            var Observed=Candidates.Select(Item=>new { ID=Item.GetID(), Name=Item.Name, Reference=BoundaryPersistentReference(Document,Item) }).ToArray();
            if(Returned==null && InsertionIDs.Length==1) {
                var Immediate=Candidates[0];
                bool ImmediateWarning=false;
                if(Immediate.GetErrorCode2(out ImmediateWarning)==0) {
                    Data=BoundaryDefinition(Document,ref Immediate,State,AllowUnavailable:true);
                    if(Data!=null) {
                        Document.ClearSelection2(true);
                        return Immediate;
                    }
                }
            }
            if(Selection.EnableContourSelection!=PriorContourSelection)
                Selection.EnableContourSelection=PriorContourSelection;
            Document.ClearSelection2(true);
            Rebuild(Document);
            var RebuiltAdded=BoundaryFeatureSnapshot(Document).Where(Item=>!Before.Contains(Item.GetID())).ToArray();
            var Rebuilt=RebuiltAdded.Where(IsBoundaryFeature).ToArray();
            var RebuiltIDs=Rebuilt.Select(Item=>Item.GetID()).Distinct().ToArray();
            State+="; rebuilt_added_features="+Json.Serialize(RebuiltAdded.Select(Item=>Row("id",Item.GetID(),"name",Item.Name,"type",Item.GetTypeName2())).ToArray());
            var ObservedIDs=AddedIDs.Concat(RebuiltIDs).Concat(SelectedIDs).Concat(new[]{ReturnedID}
                .Where(Value=>Value.HasValue).Select(Value=>Value.Value)).Distinct().ToArray();
            Check(ObservedIDs.Length==1 && Rebuilt.All(Item=>Item.GetTypeName2()==ExpectedType),
                "Boundary insertion and rebuild require exactly one new boundary identity of the requested type: "+State);
            int ID=ObservedIDs[0];
            var Part=NativeCast<IPartDoc>(Document);
            var LookupAttempts=new List<string>();
            IFeature Feature=null;
            foreach(var Observation in Observed.Where(Item=>Item.ID==ID && Item.Reference!=null)) {
                var Resolved=ResolveBoundaryPersistentReference(Document,Observation.Reference) as IFeature;
                if(Resolved==null) {
                    LookupAttempts.Add("Persistent boundary reference: unresolved or non-feature return");
                    continue;
                }
                if(Resolved.GetID()!=ID || Resolved.GetTypeName2()!=ExpectedType) {
                    LookupAttempts.Add("Persistent boundary reference returned a different native feature identity");
                    continue;
                }
                Feature=Resolved;
                break;
            }
            if(Feature==null) Feature=Rebuilt.FirstOrDefault(Item=>Item.GetID()==ID);
            string ObservedName=Observed.Where(Item=>Item.ID==ID).Select(Item=>Item.Name).FirstOrDefault();
            foreach(var Lookup in BoundaryFeatureLookups(Part,ID,ObservedName)) {
                if(Feature!=null) break;
                try {
                    Feature=Lookup.Value() as IFeature;
                    if(Feature!=null) {
                        if(Feature.GetID()!=ID || Feature.GetTypeName2()!=ExpectedType) {
                            LookupAttempts.Add(Lookup.Key+": returned a different native feature identity");
                            Feature=null;
                            continue;
                        }
                        break;
                    }
                    LookupAttempts.Add(Lookup.Key+": null or non-feature return");
                } catch(COMException Error) {
                    LookupAttempts.Add(Lookup.Key+": "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
                    Feature=null;
                }
            }
            if(Feature==null && !String.IsNullOrEmpty(ObservedName)) {
                try {
                    if(Document.Extension.SelectByID2(ObservedName,"BODYFEATURE",0,0,0,false,0,null,0)
                        && Selection.GetSelectedObjectCount2(-1)==1)
                        Feature=SelectedBoundaryFeature(Selection,1);
                    if(Feature==null) LookupAttempts.Add("BODYFEATURE reselection: no boundary feature or face owner");
                } catch(COMException Error) {
                    LookupAttempts.Add("BODYFEATURE reselection: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
                } finally { Document.ClearSelection2(true); }
            }
            Check(Feature!=null && Feature.GetID()==ID && Feature.GetTypeName2()==ExpectedType,
                "Cannot resolve rebuilt boundary by native feature ID; attempts="+Json.Serialize(LookupAttempts)+": "+State);
            Data=BoundaryDefinition(Document,ref Feature,State,AllowUnavailable:true);
            if(Data==null) {
                var ParentIDs=new HashSet<int>(Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.GetID()));
                Check(RequestedIDs.All(ParentIDs.Contains),
                    "Boundary insertion lacks the requested native profile parents: "+State);
            }
            return Feature;
        } finally {
            if(Selection.EnableContourSelection!=PriorContourSelection)
                Selection.EnableContourSelection=PriorContourSelection;
        }
    }
    static bool IsBoundaryFeature(IFeature Feature)
    {
        string Type=Feature.GetTypeName2();
        return Type=="NetBlend" || Type=="NetBlendCut";
    }
    static int NetBlendMark(int Direction,int Curve,bool Surface)
    {
        return (Surface?0:8192*(Curve+1))+Direction+1;
    }
    bool SelectNetBlendProfile(IModelDoc2 Document,ISelectionMgr Selection,IFeature Profile,bool Append,int Mark)
    {
        int Before=Selection.GetSelectedObjectCount2(-1);
        bool PriorContourSelection=Selection.EnableContourSelection;
        object Curve=null;
        var Data=Selection.CreateSelectData(); Data.Mark=Mark;
        var Sketch=Profile.GetSpecificFeature2() as ISketch;
        if(Sketch!=null) {
            var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()
                .Where(Segment=>!Segment.ConstructionGeometry).ToArray();
            if(Segments.Length==1) {
                Curve=Segments[0];
                if(Segments[0].Select4(Append,Data)) return true;
            } else if(Segments.Length>1) {
                var Contours=Array(Sketch.GetSketchContours()).Cast<ISketchContour>().ToArray();
                if(Contours.Length==1) {
                    var Members=Array(Contours[0].GetSketchSegments()).Cast<ISketchSegment>().ToArray();
                    if(Members.Length==Segments.Length
                        && Segments.All(Segment=>Members.Count(Member=>BoundarySegmentIDMatches(Member,Segment))==1)
                        && Members.All(Member=>Segments.Count(Segment=>BoundarySegmentIDMatches(Member,Segment))==1)) {
                        Curve=Contours[0];
                        Selection.EnableContourSelection=true;
                        if(Contours[0].Select2(Append,Data)) return true;
                    }
                }
            }
        }
        if(Selection.GetSelectedObjectCount2(-1)!=Before) return false;
        if(Selection.EnableContourSelection!=PriorContourSelection)
            Selection.EnableContourSelection=PriorContourSelection;
        string SelectionType;
        string SelectionName=Profile.GetNameForSelection(out SelectionType);
        if(!String.IsNullOrEmpty(SelectionName) && !String.IsNullOrEmpty(SelectionType)
            && Document.Extension.SelectByID2(SelectionName,SelectionType,0,0,0,Append,Mark,null,0)) return true;
        if(Curve==null || Selection.GetSelectedObjectCount2(-1)!=Before) return false;
        if(Curve is ISketchContour) Selection.EnableContourSelection=true;
        return Selection.AddSelectionListObject(Curve,Data);
    }
    void SelectNetBlendProfiles(IModelDoc2 Document,IFeature[][] Directions,bool Surface)
    {
        Check(Directions.Length==2,"Boundary requires two direction sets");
        Document.ClearSelection2(true);
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Marks=new List<int>();
        for(int Direction=0;Direction<Directions.Length;Direction++) {
            for(int Curve=0;Curve<Directions[Direction].Length;Curve++) {
                int Mark=NetBlendMark(Direction,Curve,Surface);
                Check(SelectNetBlendProfile(Document,Selection,Directions[Direction][Curve],Marks.Count!=0,Mark),
                    "Select boundary direction curve: direction="+Direction+" curve="+Curve+" mark="+Mark);
                Marks.Add(Mark);
            }
        }
        Check(Selection.GetSelectedObjectCount2(-1)==Marks.Count
            && Enumerable.Range(0,Marks.Count).All(Index=>Selection.GetSelectedObjectMark(Index+1)==Marks[Index]),"Boundary direction selection differs");
        for(short Direction=0;Direction<Directions.Length;Direction++) {
            for(short Curve=0;Curve<Directions[Direction].Length;Curve++)
                Document.FeatureManager.SetNetBlendCurveData(Direction,Curve,(short)swTangencyType_e.swTangencyNone,0,1,true);
            Document.FeatureManager.SetNetBlendDirectionData(Direction,NetBlendGlobalInfluence,0,false,false);
        }
    }
    bool BoundaryObjectMatches(IModelDoc2 Document,object Source,object Expected)
    {
        if(Source==null || Expected==null) return false;
        if(ReferenceEquals(Source,Expected)) return true;
        try {
            if(app.IsSame(Source,Expected)==(int)swObjectEquality.swObjectSame) return true;
        } catch(COMException) { }
        try {
            var Extension=Document.Extension;
            var Left=Extension.GetPersistReference3(Source) as byte[];
            var Right=Extension.GetPersistReference3(Expected) as byte[];
            if(Left!=null && Left.Length>0 && Right!=null && Right.Length>0
                && Extension.IsSamePersistentID(Left,Right)==(int)swObjectEquality.swObjectSame) return true;
        } catch(COMException) { }
        try {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            string LeftName,LeftType,RightName,RightType;
            int LeftKind,RightKind;
            if(!Selection.GetSelectByIdSpecification(Source,out LeftName,out LeftType,out LeftKind)) return false;
            var ExpectedFeature=Expected as IFeature;
            if(ExpectedFeature!=null && BoundarySketchSpecificationMatches(Document,LeftName,LeftType,LeftKind,ExpectedFeature)) return true;
            if(!Selection.GetSelectByIdSpecification(Expected,out RightName,out RightType,out RightKind)) return false;
            var SourceFeature=Source as IFeature;
            if(SourceFeature!=null && BoundarySketchSpecificationMatches(Document,RightName,RightType,RightKind,SourceFeature)) return true;
            if(LeftKind!=RightKind || LeftType!=RightType || String.IsNullOrEmpty(LeftName) || LeftName!=RightName) return false;
            return LeftKind==(int)swSelectType_e.swSelSKETCHES;
        } catch(COMException) { return false; }
    }
    static byte[] BoundaryPersistentReference(IModelDoc2 Document,object Source)
    {
        if(Source==null) return null;
        try {
            var Reference=Document.Extension.GetPersistReference3(Source) as byte[];
            return Reference!=null && Reference.Length>0?Reference:null;
        } catch(COMException) { return null; }
    }
    static object ResolveBoundaryPersistentReference(IModelDoc2 Document,byte[] Reference)
    {
        if(Reference==null) return null;
        try {
            int State;
            var Resolved=Document.Extension.GetObjectByPersistReference3(Reference,out State);
            return State==(int)swPersistReferencedObjectStates_e.swPersistReferencedObject_Ok?Resolved:null;
        } catch(COMException) { return null; }
    }
    object BoundaryPersistentObject(IModelDoc2 Document,object Source)
    {
        return ResolveBoundaryPersistentReference(Document,BoundaryPersistentReference(Document,Source));
    }
    bool BoundarySketchMatches(IModelDoc2 Document,ISketch Source,IFeature Profile,ISketch Sketch)
    {
        if(Source==null) return false;
        var Owner=Source as IFeature;
        if(Owner!=null) return Owner.GetID()==Profile.GetID();
        if(BoundaryObjectMatches(Document,Source,Sketch) || BoundaryObjectMatches(Document,Source,Profile)
            || BoundarySketchSelectionMatches(Document,Source,Profile)) return true;
        var Resolved=BoundaryPersistentObject(Document,Source) as IFeature;
        if(Resolved!=null) return Resolved.GetID()==Profile.GetID();
        var Selected=BoundarySelectedObject(Document,Source);
        var SelectedFeature=Selected as IFeature;
        if(SelectedFeature!=null) return SelectedFeature.GetID()==Profile.GetID();
        if(BoundaryObjectMatches(Document,Selected,Sketch) || BoundaryObjectMatches(Document,Selected,Profile)
            || BoundarySketchSelectionMatches(Document,Selected,Profile)) return true;
        try {
            var Actual=Array(Source.GetSketchSegments());
            var Expected=Array(Sketch.GetSketchSegments());
            return Actual.Length>0 && Actual.Length==Expected.Length
                && Expected.All(Item=>Actual.Count(Member=>BoundaryObjectMatches(Document,Member,Item))==1)
                && Actual.All(Member=>Expected.Count(Item=>BoundaryObjectMatches(Document,Member,Item))==1);
        } catch(COMException) { return false; }
    }
    bool BoundarySketchSelectionMatches(IModelDoc2 Document,object Source,IFeature Profile)
    {
        if(Source==null) return false;
        try {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            string Name=null,Type=null;
            int SelectionType=0;
            try {
                if(Selection.GetSelectByIdSpecification(Source,out Name,out Type,out SelectionType)
                    && BoundarySketchSpecificationMatches(Document,Name,Type,SelectionType,Profile)) return true;
            } catch(COMException) { }
            return BoundaryReadSourceSelection(Document,Selection,Source,Current=> {
                if(Current.GetSelectedObjectCount2(-1)!=1) return false;
                double X,Y,Z;
                return Current.GetSelectionSpecification(1,out Name,out Type,out SelectionType,out X,out Y,out Z);
            },()=>BoundarySketchSpecificationMatches(Document,Name,Type,SelectionType,Profile));
        } catch(COMException) { return false; }
    }
    bool BoundarySketchSpecificationMatches(IModelDoc2 Document,string Name,string Type,int SelectionType,IFeature Profile)
    {
        if(SelectionType!=(int)swSelectType_e.swSelSKETCHES || String.IsNullOrEmpty(Name) || String.IsNullOrEmpty(Type)) return false;
        try {
            string ExpectedType;
            string ExpectedName=Profile.GetNameForSelection(out ExpectedType);
            if(Name==ExpectedName && Type==ExpectedType) return true;
        } catch(COMException) { }
        try {
            var Named=NativeCast<IPartDoc>(Document).FeatureByName(Name) as IFeature;
            return Named!=null && Named.GetID()==Profile.GetID() && Named.GetTypeName2()==Profile.GetTypeName2();
        } catch(COMException) { return false; }
    }
    bool BoundarySelectSource(IModelDoc2 Document,ISelectionMgr Selection,object Source,bool Append)
    {
        var Data=Selection.CreateSelectData();
        var Feature=Source as IFeature;
        if(Feature!=null) return Feature.Select2(Append,0);
        var Segment=Source as ISketchSegment;
        if(Segment!=null) return Segment.Select4(Append,Data);
        var Contour=Source as ISketchContour;
        if(Contour!=null) {
            Selection.EnableContourSelection=true;
            return Contour.Select2(Append,Data);
        }
        var Region=Source as ISketchRegion;
        if(Region!=null) {
            Selection.EnableContourSelection=true;
            return Region.Select2(Append,Data);
        }
        var Path=Source as ISketchPath;
        if(Path!=null) return Path.Select(Append,Data);
        var Entity=Source as IEntity;
        if(Entity!=null) return Entity.Select4(Append,Data);
        string Name,Type;
        int Kind;
        return Selection.GetSelectByIdSpecification(Source,out Name,out Type,out Kind)
            && !String.IsNullOrEmpty(Name) && !String.IsNullOrEmpty(Type)
            && Document.Extension.SelectByID2(Name,Type,0,0,0,Append,0,null,0);
    }
    bool BoundaryReadSourceSelection(IModelDoc2 Document,ISelectionMgr Selection,object Source,Func<ISelectionMgr,bool> Read,Func<bool> Verify=null)
    {
        if(Source==null) return false;
        var Group=Source is System.Array?Array(Source):null;
        if(Group!=null && (Group.Length==0 || Group.Any(Member=>Member==null || Member is System.Array))) return false;
        DispatchWrapper[] Wrapped=null;
        try {
            if(Group!=null) Wrapped=Group.Select(Member=>new DispatchWrapper(Member)).ToArray();
        } catch(InvalidCastException) { }
        catch(COMException) { }
        var Attempts=new List<Func<bool>>();
        if(Wrapped!=null)
            foreach(bool DefaultData in new[]{true,false})
                Attempts.Add(()=>Selection.AddSelectionListObjects(Wrapped,DefaultData?null:Selection.CreateSelectData())==Group.Length);
        foreach(bool DefaultData in new[]{true,false}) {
            Attempts.Add(()=> {
                object SelectData=DefaultData?null:Selection.CreateSelectData();
                return Group==null?Selection.AddSelectionListObject(Source,SelectData)
                    :Group.All(Member=>Selection.AddSelectionListObject(Member,SelectData));
            });
        }
        Attempts.Add(()=> {
            var Members=Group??new[]{Source};
            for(int Index=0;Index<Members.Length;Index++)
                if(!BoundarySelectSource(Document,Selection,Members[Index],Index!=0)) return false;
            return true;
        });
        foreach(var Attempt in Attempts) {
            bool ReadOk=false;
            bool PriorContourSelection=Selection.EnableContourSelection;
            Selection.SuspendSelectionList();
            try {
                if((Group??new[]{Source}).Any(Member=>Member is ISketchContour || Member is ISketchRegion))
                    Selection.EnableContourSelection=true;
                bool Added=Attempt();
                ReadOk=Added && Selection.GetSelectedObjectCount2(-1)>=(Group==null?1:Group.Length) && Read(Selection);
            } catch(COMException) { }
            finally {
                try {
                    if(Selection.EnableContourSelection!=PriorContourSelection)
                        Selection.EnableContourSelection=PriorContourSelection;
                } finally { Selection.ResumeSelectionList2(false); }
            }
            try {
                if(ReadOk && (Verify==null || Verify())) return true;
            } catch(COMException) { }
        }
        return false;
    }
    object BoundarySelectedObject(IModelDoc2 Document,object Source)
    {
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        object Selected=null;
        return BoundaryReadSourceSelection(Document,Selection,Source,Current=> {
            if(Current.GetSelectedObjectCount2(-1)!=1) return false;
            Selected=Current.GetSelectedObject6(1,-1);
            return Selected!=null;
        })?Selected:null;
    }
    bool[] BoundaryReselectedProfileMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches)
    {
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Matches=new bool[Profiles.Length];
        object[] Members=null;
        bool Read=BoundaryReadSourceSelection(Document,Selection,Source,Current=> {
            int Count=Current.GetSelectedObjectCount2(-1);
            Matches=new bool[Profiles.Length];
            if(Count==1) {
                Matches=BoundarySelectionSpecification(Document,Current,1,Profiles);
                if(Matches.Any(Value=>Value)) return true;
            }
            Members=Enumerable.Range(1,Count)
                .Select(Index=>Current.GetSelectedObject6(Index,-1)).ToArray();
            return Members.All(Member=>Member!=null);
        },()=> {
            if(Matches.Any(Value=>Value)) return true;
            Matches=Profiles.Select((Profile,Target)=>BoundaryGroupMatches(Document,Members,Profile,Sketches[Target])).ToArray();
            return Matches.Any(Value=>Value);
        });
        if(Read) return Matches;
        if(Source is System.Array) {
            var Group=Array(Source);
            var Resolved=Group.Select(Member=>BoundarySelectedObject(Document,Member)??Member).ToArray();
            if(Resolved.Length>0 && Resolved.All(Member=>Member!=null))
                return Profiles.Select((Profile,Target)=>BoundaryGroupMatches(Document,Resolved,Profile,Sketches[Target])).ToArray();
        }
        return new bool[Profiles.Length];
    }
    bool[] BoundarySelectionSpecification(IModelDoc2 Document,ISelectionMgr Selection,int Slot,IFeature[] Profiles)
    {
        string Name,Type; int SelectionType; double X,Y,Z;
        try {
            if(!Selection.GetSelectionSpecification(Slot,out Name,out Type,out SelectionType,out X,out Y,out Z)
                || SelectionType!=(int)swSelectType_e.swSelSKETCHES || String.IsNullOrEmpty(Name)) return new bool[Profiles.Length];
        } catch(COMException) { return new bool[Profiles.Length]; }
        return Profiles.Select(Profile=>BoundarySketchSpecificationMatches(Document,Name,Type,SelectionType,Profile)).ToArray();
    }
    bool BoundarySegmentIDMatches(ISketchSegment Source,ISketchSegment Expected)
    {
        if(Source.GetType()!=Expected.GetType()) return false;
        var ID=Array(Source.GetID()); var ExpectedID=Array(Expected.GetID());
        return ID.Length==2 && ExpectedID.Length==2 && ID.Select(Convert.ToInt32).SequenceEqual(ExpectedID.Select(Convert.ToInt32));
    }
    bool BoundarySegmentMatches(IModelDoc2 Document,ISketchSegment Source,ISketchSegment Expected,IFeature Profile,ISketch Sketch)
    {
        if(Source.GetType()!=Expected.GetType()) return false;
        if(BoundaryObjectMatches(Document,Source,Expected)) return true;
        return BoundarySegmentIDMatches(Source,Expected)
            && BoundarySketchMatches(Document,Source.GetSketch(),Profile,Sketch);
    }
    bool BoundaryMembersMatch(IModelDoc2 Document,ISketch Owner,object MembersValue,IFeature Profile,ISketch Sketch,ISketchSegment[] Segments)
    {
        var Members=Array(MembersValue).Cast<ISketchSegment>().ToArray();
        if(Members.Length==0 || Members.Length!=Segments.Length) return false;
        bool SameOwner=BoundarySketchMatches(Document,Owner,Profile,Sketch);
        Func<ISketchSegment,ISketchSegment,bool> Matches=(Member,Expected)=>SameOwner
            ?(BoundaryObjectMatches(Document,Member,Expected) || BoundarySegmentIDMatches(Member,Expected)):BoundarySegmentMatches(Document,Member,Expected,Profile,Sketch);
        return Segments.All(Expected=>Members.Count(Member=>Matches(Member,Expected))==1)
            && Members.All(Member=>Segments.Count(Expected=>Matches(Member,Expected))==1);
    }
    bool BoundaryRegionMatches(IModelDoc2 Document,ISketchRegion Region,IFeature Profile,ISketch Sketch,ISketchSegment[] Segments)
    {
        if(Segments.Length==0) return false;
        var Contours=Array(Sketch.GetSketchContours()).Cast<ISketchContour>().ToArray();
        if(Contours.Length==0 || Contours.Any(Contour=>!Contour.IsClosed())) return false;
        var ActualEdges=Array(Region.GetEdges());
        if(ActualEdges.Length==0) return false;
        if(BoundaryProfileEdgeSets(Document,Profile,Sketch,Segments,Contours).Any(ExpectedEdges=>ExpectedEdges.Length==ActualEdges.Length
            && ExpectedEdges.All(Expected=>ActualEdges.Count(Item=>BoundaryObjectMatches(Document,Item,Expected))==1)
            && ActualEdges.All(Item=>ExpectedEdges.Count(Expected=>BoundaryObjectMatches(Document,Item,Expected))==1))) return true;
        var Members=Contours.SelectMany(Contour=>Array(Contour.GetSketchSegments())).ToArray();
        if(!BoundaryMembersMatch(Document,Sketch,Members,Profile,Sketch,Segments)) return false;
        var Regions=Array(Sketch.GetSketchRegions()).Cast<ISketchRegion>().ToArray();
        return Contours.Length==1 && Regions.Length==1 && Regions[0].GetEdgesCount()==ActualEdges.Length
            && (BoundaryObjectMatches(Document,Region,Regions[0]) || BoundarySketchMatches(Document,Region.Sketch,Profile,Sketch));
    }
    bool BoundaryEdgeSourceMatches(IModelDoc2 Document,object Source,IEdge Edge)
    {
        if(BoundaryObjectMatches(Document,Source,Edge)) return true;
        if(!(Source is ICurve)) return false;
        try { return BoundaryObjectMatches(Document,Source,Edge.GetCurve()); }
        catch(COMException) { return false; }
    }
    bool BoundaryFaceEdgesMatch(IModelDoc2 Document,IFace2 Face,object[] ExpectedEdges)
    {
        try {
            var Edges=Array(Face.GetEdges());
            return Edges.Length>0 && Edges.Length==ExpectedEdges.Length && Edges.Length==Face.GetEdgeCount()
                && Edges.All(Edge=>ExpectedEdges.Count(Expected=>BoundaryObjectMatches(Document,Edge,Expected))==1)
                && ExpectedEdges.All(Expected=>Edges.Count(Edge=>BoundaryObjectMatches(Document,Edge,Expected))==1);
        } catch(COMException) { return false; }
    }
    bool BoundaryFaceProfileMatches(IModelDoc2 Document,IFace2 Face,IFeature Profile,ISketch Sketch,ISketchSegment[] Segments)
    {
        try {
            var Contours=Array(Sketch.GetSketchContours()).Cast<ISketchContour>().ToArray();
            if(Contours.Length==0 || Contours.Any(Contour=>!Contour.IsClosed())) return false;
            return BoundaryProfileEdgeSets(Document,Profile,Sketch,Segments,Contours)
                .Any(Edges=>BoundaryFaceEdgesMatch(Document,Face,Edges));
        } catch(COMException) { return false; }
    }
    IEnumerable<IEdge[]> BoundaryProfileEdgeSets(IModelDoc2 Document,IFeature Profile,ISketch Sketch,ISketchSegment[] Segments,ISketchContour[] Contours)
    {
        var Members=Contours.SelectMany(Contour=>Array(Contour.GetSketchSegments())).ToArray();
        if(!BoundaryMembersMatch(Document,Sketch,Members,Profile,Sketch,Segments)) yield break;
        int Count=Contours.Sum(Contour=>Contour.GetEdgesCount());
        IEdge[] ContourEdges=null;
        try { ContourEdges=Contours.SelectMany(Contour=>Array(Contour.GetEdges())).Cast<IEdge>().ToArray(); }
        catch(COMException) { }
        if(Count>0 && ContourEdges!=null && ContourEdges.Length==Count && ContourEdges.All(Edge=>Edge!=null)) yield return ContourEdges;
        if(Count<=0 || Contours.Any(Contour=>!Contour.IsClosed())) yield break;
        IEdge[] RegionEdges=null;
        try {
            var Regions=Array(Sketch.GetSketchRegions()).Cast<ISketchRegion>().ToArray();
            if(Regions.Length==1 && Regions[0].GetEdgesCount()==Count)
                RegionEdges=Array(Regions[0].GetEdges()).Cast<IEdge>().ToArray();
        } catch(COMException) { }
        if(RegionEdges!=null && RegionEdges.Length==Count && RegionEdges.All(Edge=>Edge!=null)) yield return RegionEdges;
    }
    bool BoundaryCurveMemberMatches(IModelDoc2 Document,object Source,object Selected)
    {
        if(BoundaryObjectMatches(Document,Source,Selected)) return true;
        var SourceFace=Source as IFace2;
        var SelectedFace=Selected as IFace2;
        try {
            if(SourceFace!=null && Selected is ISketchContour)
                return BoundaryFaceEdgesMatch(Document,SourceFace,Array(((ISketchContour)Selected).GetEdges()));
            if(SourceFace!=null && Selected is ISketchRegion)
                return BoundaryFaceEdgesMatch(Document,SourceFace,Array(((ISketchRegion)Selected).GetEdges()));
            if(SelectedFace!=null && Source is ISketchContour)
                return BoundaryFaceEdgesMatch(Document,SelectedFace,Array(((ISketchContour)Source).GetEdges()));
            if(SelectedFace!=null && Source is ISketchRegion)
                return BoundaryFaceEdgesMatch(Document,SelectedFace,Array(((ISketchRegion)Source).GetEdges()));
        } catch(COMException) { return false; }
        if(Source is ICurve && Selected is IEdge)
            return BoundaryEdgeSourceMatches(Document,Source,(IEdge)Selected);
        if(Selected is ICurve && Source is IEdge)
            return BoundaryEdgeSourceMatches(Document,Selected,(IEdge)Source);
        try {
            if(Source is ICurve && Selected is ISketchSegment)
                return BoundaryObjectMatches(Document,Source,((ISketchSegment)Selected).GetCurve());
            if(Selected is ICurve && Source is ISketchSegment)
                return BoundaryObjectMatches(Document,Selected,((ISketchSegment)Source).GetCurve());
        } catch(COMException) { }
        return false;
    }
    bool BoundaryProfileMatches(IModelDoc2 Document,object Source,IFeature Profile,ISketch Sketch)
    {
        if(Source==null) return false;
        if(Source is System.Array) return BoundaryGroupMatches(Document,Array(Source),Profile,Sketch);
        var Contour=Source as ISketchContour;
        var Region=Source as ISketchRegion;
        var Segment=Source as ISketchSegment;
        var Path=Source as ISketchPath;
        var Face=Source as IFace2;
        if(Contour==null && Region==null && Segment==null && Path==null && Face==null) {
            var Feature=Source as IFeature;
            if(Feature!=null) return Feature.GetID()==Profile.GetID();
            var SourceSketch=Source as ISketch;
            if(SourceSketch!=null) return BoundarySketchMatches(Document,SourceSketch,Profile,Sketch);
            if(BoundaryObjectMatches(Document,Source,Profile) || BoundaryObjectMatches(Document,Source,Sketch)
                || BoundarySketchSelectionMatches(Document,Source,Profile)) return true;
        }
        var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().Where(Item=>!Item.ConstructionGeometry).ToArray();
        if(Face!=null) return BoundaryFaceProfileMatches(Document,Face,Profile,Sketch,Segments);
        if(Region!=null) return BoundaryRegionMatches(Document,Region,Profile,Sketch,Segments);
        if(Contour!=null) return BoundaryMembersMatch(Document,Contour.Sketch,Contour.GetSketchSegments(),Profile,Sketch,Segments);
        if(Path!=null) return BoundaryMembersMatch(Document,Path.GetSketch(),Path.GetSketchSegments(),Profile,Sketch,Segments);
        if(Segments.Length!=1) return false;
        if(Segment!=null) return BoundarySegmentMatches(Document,Segment,Segments[0],Profile,Sketch);
        if(BoundaryObjectMatches(Document,Source,Segments[0])
            || BoundaryObjectMatches(Document,Source,Segments[0].GetCurve())) return true;
        if(Source is IEdge || Source is ICurve) {
            try {
                var Contours=Array(Sketch.GetSketchContours()).Cast<ISketchContour>().ToArray();
                if(BoundaryProfileEdgeSets(Document,Profile,Sketch,Segments,Contours)
                    .Any(Edges=>Edges.Length==1 && BoundaryEdgeSourceMatches(Document,Source,Edges[0]))) return true;
            } catch(COMException) { }
        }
        return false;
    }
    bool BoundaryGroupMatches(IModelDoc2 Document,object[] Sources,IFeature Profile,ISketch Sketch)
    {
        if(Sources.Length==1) return BoundaryProfileMatches(Document,Sources[0],Profile,Sketch);
        var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().Where(Item=>!Item.ConstructionGeometry).ToArray();
        if(Sources.Length==0 || Segments.Length==0) return false;
        Func<object,ISketchSegment,bool> SegmentMatches=(Source,Segment)=>Source is ISketchSegment
            ?BoundarySegmentMatches(Document,(ISketchSegment)Source,Segment,Profile,Sketch)
            :BoundaryObjectMatches(Document,Source,Segment) || BoundaryObjectMatches(Document,Source,Segment.GetCurve());
        if(Sources.Length==Segments.Length
            && Segments.All(Segment=>Sources.Count(Source=>SegmentMatches(Source,Segment))==1)
            && Sources.All(Source=>Segments.Count(Segment=>SegmentMatches(Source,Segment))==1)) return true;
        var Contours=Array(Sketch.GetSketchContours()).Cast<ISketchContour>().ToArray();
        foreach(var Edges in BoundaryProfileEdgeSets(Document,Profile,Sketch,Segments,Contours)) {
            if(Edges.Length==Sources.Length
                && Edges.All(Edge=>Sources.Count(Source=>BoundaryEdgeSourceMatches(Document,Source,Edge))==1)
                && Sources.All(Source=>Edges.Count(Edge=>BoundaryEdgeSourceMatches(Document,Source,Edge))==1)) return true;
            if(Sources.Length!=Segments.Length) continue;
            Func<object,ISketchSegment,bool> Matches=(Source,Segment)=>SegmentMatches(Source,Segment)
                || Edges.Any(Edge=>BoundaryEdgeSourceMatches(Document,Source,Edge)
                        && BoundaryObjectMatches(Document,Edge.GetCurve(),Segment.GetCurve()));
            if(Segments.All(Segment=>Sources.Count(Source=>Matches(Source,Segment))==1)
                && Sources.All(Source=>Segments.Count(Segment=>Matches(Source,Segment))==1)) return true;
        }
        return false;
    }
    static int[][] BoundaryDirectionSlots(ISelectionMgr Selection,int Direction,int Count)
    {
        const int GroupFlag=4096, DirectionMask=GroupFlag-1, CurveIndexShift=13;
        var Slots=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1))
            .Select(Index=>new {Index,Mark=Selection.GetSelectedObjectMark(Index)})
            .Where(Slot=>Slot.Mark>0 && (Slot.Mark&DirectionMask)==Direction+1).ToArray();
        if(Slots.All(Slot=>Slot.Mark==Direction+1)) {
            if(Slots.Length!=Count) return new int[0][];
            return Slots.Select(Slot=>new[]{Slot.Index}).ToArray();
        }
        var Indexed=Slots.GroupBy(Slot=>Slot.Mark>>CurveIndexShift).OrderBy(Group=>Group.Key).ToArray();
        if(Indexed.Length!=Count || Indexed.Any(Group=>Group.Key==0)) return new int[0][];
        if(Indexed.Any(Group=>Group.Count()>1 && Group.Any(Slot=>(Slot.Mark&GroupFlag)==0))) return new int[0][];
        return Indexed.Select(Group=>Group.Select(Slot=>Slot.Index).ToArray()).ToArray();
    }
    object[] BoundaryDirectionSources(IModelDoc2 Document,IBoundaryBossFeatureData Data,int Direction,int[] ProfileIds)
    {
        int Count=Data.GetCurvesCount(Direction);
        var Sources=Array(Direction==0?Data.D1Curves:Data.D2Curves);
        if(Sources.Length==Count) return Sources;

        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Groups=BoundaryDirectionSlots(Selection,Direction,Count);
        var Members=Sources.SelectMany(Source=>Source is System.Array?Array(Source):new[]{Source}).ToArray();
        string Context="direction="+Direction+" curves="+Count+" array_entries="+Sources.Length
            +" members="+Members.Length+" selection_groups="+Json.Serialize(Groups);
        if(Groups.Length!=Count || Groups.Sum(Group=>Group.Length)!=Members.Length)
            return BoundaryPartitionSources(Document,Members,Count,ProfileIds,Direction,Context);
        var Result=new object[Count];
        int Offset=0;
        for(int Curve=0;Curve<Count;Curve++) {
            var Selected=Groups[Curve].Select(Slot=>Selection.GetSelectedObject6(Slot,-1)).ToArray();
            var Actual=Members.Skip(Offset).Take(Selected.Length).ToArray();
            var Equalities=Actual.Select(Source=>Selected.Select(Item=>BoundaryCurveMemberMatches(Document,Source,Item)).ToArray()).ToArray();
            for(int Index=0;Index<Actual.Length;Index++) {
                if(Equalities[Index].Any(Value=>Value)) continue;
                var Reselected=BoundarySelectedObject(Document,Actual[Index]);
                Equalities[Index]=Selected.Select(Item=>BoundaryCurveMemberMatches(Document,Reselected,Item)).ToArray();
                if(Equalities[Index].Any(Value=>Value)) continue;
                var Resolved=BoundaryPersistentSource(Document,Actual[Index]);
                Equalities[Index]=Selected.Select(Item=>BoundaryCurveMemberMatches(Document,Resolved,BoundaryPersistentSource(Document,Item))).ToArray();
            }
            if(!Equalities.All(Row=>Row.Count(Value=>Value)==1)
                || !Enumerable.Range(0,Selected.Length).All(Index=>Equalities.Count(Row=>Row[Index])==1))
                return BoundaryPartitionSources(Document,Members,Count,ProfileIds,Direction,
                    "selection member identity unresolved at curve="+Curve+" "+Context);
            Result[Curve]=Actual.Length==1?Actual[0]:Actual;
            Offset+=Actual.Length;
        }
        return Result;
    }
    object[] BoundaryPartitionSources(IModelDoc2 Document,object[] Members,int Count,int[] ProfileIds,int Direction,string Context)
    {
        var Tree=Features(Document);
        var Profiles=ProfileIds.Select(Id=>Tree.Single(Profile=>Profile.GetID()==Id)).ToArray();
        var Sketches=Profiles.Select(Profile=>NativeCast<ISketch>(Profile.GetSpecificFeature2())).ToArray();
        var Selections=BoundaryDirectionSelections(Document,Direction,Count,Profiles,Sketches);
        var Partitions=new List<object[]>();
        BoundaryProfilePartitions(Document,Members,0,Count,Profiles,Sketches,Selections,new List<object>(),Partitions);
        Check(Partitions.Count==1,"Boundary curve array has no unique ordered profile grouping: "+Context
            +" candidate_groupings="+Partitions.Count);
        return Partitions[0];
    }
    void BoundaryProfilePartitions(IModelDoc2 Document,object[] Members,int Offset,int Remaining,IFeature[] Profiles,ISketch[] Sketches,bool[][] Selections,List<object> Current,List<object[]> Results)
    {
        if(Remaining==0) {
            if(Offset==Members.Length) Results.Add(Current.ToArray());
            return;
        }
        for(int Length=1;Length<=Members.Length-Offset-Remaining+1 && Results.Count<2;Length++) {
            if(Remaining==1 && Offset+Length!=Members.Length) continue;
            object Source=Length==1?Members[Offset]:Members.Skip(Offset).Take(Length).ToArray();
            object Resolved;
            var Matches=BoundarySourceMatches(Document,Source,Profiles,Sketches,out Resolved);
            if(Matches.Count(Value=>Value)!=1) continue;
            if(Current.Count<Selections.Length && Selections[Current.Count].Any(Value=>Value)
                && !Matches.SequenceEqual(Selections[Current.Count])) continue;
            Current.Add(Source);
            BoundaryProfilePartitions(Document,Members,Offset+Length,Remaining-1,Profiles,Sketches,Selections,Current,Results);
            Current.RemoveAt(Current.Count-1);
        }
    }
    bool[][] BoundaryDirectionSelections(IModelDoc2 Document,int Direction,int Count,IFeature[] Profiles,ISketch[] Sketches)
    {
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Groups=BoundaryDirectionSlots(Selection,Direction,Count);
        var Sources=Groups.Select(Group=>new {
            Source=Group.Length==1?Selection.GetSelectedObject6(Group[0],-1)
                :Group.Select(Index=>Selection.GetSelectedObject6(Index,-1)).ToArray(),
            Specification=Group.Length==1?BoundarySelectionSpecification(Document,Selection,Group[0],Profiles):new bool[Profiles.Length]
        }).ToArray();
        return Sources.Select(Item=> {
            object Resolved;
            var Matches=BoundarySourceMatches(Document,Item.Source,Profiles,Sketches,out Resolved);
            return Matches.Any(Value=>Value)?Matches:Item.Specification;
        }).ToArray();
    }
    static bool BoundaryOpaqueSource(object Source)
    {
        if(Source is System.Array) {
            var Members=Array(Source);
            return Members.Length>0 && Members.All(BoundaryOpaqueSource);
        }
        return Source!=null && !(Source is IFeature) && !(Source is ISketch)
            && !(Source is ISketchContour) && !(Source is ISketchRegion) && !(Source is ISketchSegment)
            && !(Source is ISketchPath) && !(Source is IEdge) && !(Source is IFace2);
    }
    object BoundaryPersistentSource(IModelDoc2 Document,object Source)
    {
        if(Source is System.Array) {
            var Members=Array(Source);
            var Resolved=Members.Select(Member=>BoundaryPersistentSource(Document,Member)).ToArray();
            return Members.Where((Member,Index)=>!ReferenceEquals(Member,Resolved[Index])).Any()?Resolved:Source;
        }
        if(!BoundaryOpaqueSource(Source)) return Source;
        return BoundaryPersistentObject(Document,Source)??Source;
    }
    bool[] BoundarySourceMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches,out object Resolved)
    {
        Resolved=Source;
        var Matches=Profiles.Select((Profile,Target)=>BoundaryProfileMatches(Document,Source,Profile,Sketches[Target])).ToArray();
        if(Source!=null && !Matches.Any(Value=>Value))
            Matches=BoundaryReselectedProfileMatches(Document,Source,Profiles,Sketches);
        if(Source!=null && !Matches.Any(Value=>Value)) {
            Resolved=BoundaryPersistentSource(Document,Source);
            if(!ReferenceEquals(Resolved,Source)) {
                var ResolvedSource=Resolved;
                Matches=Profiles.Select((Profile,Target)=>BoundaryProfileMatches(Document,ResolvedSource,Profile,Sketches[Target])).ToArray();
                if(!Matches.Any(Value=>Value))
                    Matches=BoundaryReselectedProfileMatches(Document,Resolved,Profiles,Sketches);
            }
        }
        return Matches;
    }
    int[][] BoundaryProfileEqualities(IModelDoc2 Document,object[] Sources,int[] ProfileIds,int Direction)
    {
        var FeaturesInRollback=Features(Document);
        var Profiles=ProfileIds.Select(Id=>FeaturesInRollback.Single(Profile=>Profile.GetID()==Id)).ToArray();
        var Sketches=Profiles.Select(Profile=>NativeCast<ISketch>(Profile.GetSpecificFeature2())).ToArray();
        var Equalities=new List<bool[]>();
        var ResolvedSources=(object[])Sources.Clone();
        for(int Index=0;Index<Sources.Length;Index++) {
            Equalities.Add(BoundarySourceMatches(Document,Sources[Index],Profiles,Sketches,out ResolvedSources[Index]));
        }
        if(Enumerable.Range(0,Sources.Length).Any(Index=>BoundaryOpaqueSource(ResolvedSources[Index]) && !Equalities[Index].Any(Value=>Value))) {
            var Selections=BoundaryDirectionSelections(Document,Direction,Sources.Length,Profiles,Sketches);
            if(Selections.Length==Sources.Length && Selections.All(Values=>Values.Count(Value=>Value)==1)
                && Enumerable.Range(0,Sources.Length).All(Index=>Equalities[Index].SequenceEqual(Selections[Index])
                    || (BoundaryOpaqueSource(ResolvedSources[Index]) && !Equalities[Index].Any(Value=>Value)))) {
                for(int Index=0;Index<Sources.Length;Index++)
                    if(!Equalities[Index].Any(Value=>Value)) Equalities[Index]=Selections[Index];
            }
        }
        return Equalities.Select(Values=>Values.Select(Value=>Value?(int)swObjectEquality.swObjectSame:(int)swObjectEquality.swObjectNotSame).ToArray()).ToArray();
    }
    IFeature InsertSolidBoundary(IModelDoc2 Document,IFeature First,IFeature Second,bool Cut)
    {
        const short Direction1=0;
        short Type=(short)(Cut?3:0);
        string Call=(Cut?"cut; global influence":"base; global influence")+"; profiles="+First.Name+", "+Second.Name;
        var ProfileIds=new[]{First.GetID(),Second.GetID()};
        IBoundaryBossFeatureData Data;
        var Feature=InsertBoundary(Document,Type,new[]{new[]{First,Second},new IFeature[0]},Call,out Data);
        if(Data==null) return Feature;
        Document.ClearSelection2(true);
        Check(Data.AccessSelections(Document,null),"Access boundary definition: "+Call);
        try {
            var Sources=BoundaryDirectionSources(Document,Data,Direction1,ProfileIds);
            var Primary=Data.GetCurvesCount(0); var Secondary=Data.GetCurvesCount(1);
            Check(Primary==2 && Secondary==0 && Sources.Length==2,
                "Boundary profile counts differ: primary="+Primary+" secondary="+Secondary+" sources="+Sources.Length+" "+Call);
            Check(!Data.IsThinFeature(),"Boundary unexpectedly thin: "+Call);
            for(int Index=0;Index<2;Index++) {
                var Tangency=Data.GetGuideTangencyType(0,Index);
                Check(Tangency==(int)swBoundaryBossTangencyType_e.swBoundaryBossTangency_None,"Boundary tangency differs: index="+Index+" value="+Tangency+" "+Call);
            }
            var Matches=BoundaryProfileEqualities(Document,Sources,ProfileIds,Direction1);
            Check(Matches.Select((Values,Index)=>Values.SequenceEqual(ProfileIds.Select((Id,Target)=>Index==Target?1:0))).All(Value=>Value),
                "Boundary owner differs: equalities="+Json.Serialize(Matches)+" interfaces="+Json.Serialize(Sources.Select(Source=>Row(
                    "feature",Source is IFeature,"sketch",Source is ISketch,"contour",Source is ISketchContour,"region",Source is ISketchRegion,"segment",Source is ISketchSegment,"path",Source is ISketchPath,"edge",Source is IEdge,"curve",Source is ICurve,
                    "group_count",Source is System.Array?Array(Source).Length:(int?)null)).ToArray())+" "+Call);
        } finally { Data.ReleaseSelectionAccess(); }
        return Feature;
    }

    void LoftPairBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); bool Boundary=TextValue(MapValue(Program["operation"]),"kind")=="boundary_pair"; bool Cut=Method=="cut", Surface=Method=="surface";
        if(Cut) ProgramSeed(Document,Row("kind","block","width_mm",40,"depth_mm",20,"height_mm",10),"XY");
        IFace2 Face=Cut?ReferenceFace(Document,new[]{0.0,0,1}):null;
        var First=LoftSketch(Document,null,Face,"LoftProfileA",Cut?10:0,Cut?15:0,Cut?5:0,Cut?25:20,Cut?15:Surface?0:20,Surface);
        Document.ClearSelection2(true); Check(Document.Extension.SelectByID2("Front Plane","PLANE",0,0,0,false,0,null,0),"Select loft offset origin plane");
        var Plane=Document.FeatureManager.InsertRefPlane(8,Cut?.004:.010,0,0,0,0) as IFeature;
        Check(Plane!=null && Plane.GetTypeName2()=="RefPlane","Create loft offset plane"); Plane.Name="LoftPlane";
        var Second=LoftSketch(Document,Plane,null,"LoftProfileB",Cut?4:10,Cut?18:Surface?0:5,Cut?8:Surface?10:5,Cut?22:Surface?20:15,Cut?12:Surface?10:15,Surface);
        Document.ClearSelection2(true);
        IFeature Created=null;
        if(Boundary) Created=InsertSolidBoundary(Document,First,Second,Cut);
        else {
            Check(First.Select2(false,1) && Second.Select2(true,1),"Select ordered loft profiles");
            if(Method=="boss") Created=Document.FeatureManager.InsertProtrusionBlend2(false,false,false,1,0,0,1,1,false,false,false,0,0,0,false,false,true,0);
            else if(Cut) Created=Document.FeatureManager.InsertCutBlend(false,false,false,1,0,0,false,0,0,0,true,true);
            else { Document.InsertLoftRefSurface2(false,false,false,1,0,0); Rebuild(Document); Created=Features(Document).SingleOrDefault(Item=>Item.GetTypeName2()=="BlendRefSurface"); }
            Check(Created!=null && Created.GetTypeName2()==(Cut?"BlendCut":Surface?"BlendRefSurface":"Blend"),
                "Create typed loft feature for "+Method);
        }
        Created.Name="LoftFeature"; Document.ClearSelection2(true); Rebuild(Document);
    }
    Dictionary<string,object> LoftPairMeasure(IModelDoc2 Document,string Label,Dictionary<string,object> Program)
    {
        string Method=TextValue(MapValue(Program["operation"]),"method"); bool Boundary=TextValue(MapValue(Program["operation"]),"kind")=="boundary_pair"; bool Surface=Method=="surface";
        var Reading=Measure(Document,Label,false); var Part=NativeCast<IPartDoc>(Document);
        var Solids=Array(Part.GetBodies2(0,false)).Cast<IBody2>().ToArray(); var Sheets=Array(Part.GetBodies2(1,false)).Cast<IBody2>().ToArray();
        Check(Solids.Length==(Surface?0:1) && Sheets.Length==(Surface?1:0),"Loft body census differs"); Reading["surface_body_count"]=Sheets.Length;
        var Body=Surface?Sheets[0]:Solids[0]; if(!Surface) Reading["result_body"]=MirrorBodyWitness(Body,MirrorMass(Body));
        var Faces=Array(Body.GetFaces()).Cast<IFace2>().ToArray();
        Reading["loft_geometry"]=Row("bounds_mm",MirrorBounds(Body),"face_count",Faces.Length,"all_planar",Faces.All(Face=>NativeCast<ISurface>(Face.GetSurface()).IsPlane()),
            "area_mm2",Faces.Sum(Face=>Face.GetArea())*1e6,"vertices_mm",Array(Body.GetVertices()).Cast<IVertex>().Select(Vertex=>((double[])Vertex.GetPoint()).Select(Value=>Value*1000).ToArray()).ToArray());
        var Tree=Features(Document); Reading["feature_tree"]=Tree.Select(Feature=> { bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profiles=new[]{Tree.Single(Feature=>Feature.Name=="LoftProfileA"),Tree.Single(Feature=>Feature.Name=="LoftProfileB")};
        Reading["loft_profiles"]=Profiles.Select(Profile=> { var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
            return Row("fully_defined",Sketch.GetConstrainedStatus()==3,"segments",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray()); }).ToArray();
        if(Boundary) {
            var Owner=Tree.Single(Feature=>Feature.Name=="LoftFeature");
            var Attempts=new List<string>();
            var Data=BoundaryDefinition(Document,ref Owner,"Measure boundary profiles",AllowUnavailable:true,Diagnostics:Attempts);
            if(Data==null) {
                Reading["loft_controls"]=Row("definition_available",false,"definition_attempts",Attempts.ToArray());
                return Reading;
            }
            var ProfileIds=Profiles.Select(Profile=>Profile.GetID()).ToArray();
            Document.ClearSelection2(true);
            Check(Data.AccessSelections(Document,null),"Access boundary profiles");
            try {
                var Sources=BoundaryDirectionSources(Document,Data,0,ProfileIds);
                Reading["loft_controls"]=Row("profile_count",Data.GetCurvesCount(0),"second_direction_count",Data.GetCurvesCount(1),
                    "source_equalities",BoundaryProfileEqualities(Document,Sources,ProfileIds,0),
                    "thin",Data.IsThinFeature(),"tangencies",Enumerable.Range(0,Sources.Length).Select(Index=>Data.GetGuideTangencyType(0,Index)).ToArray());
            } finally { Data.ReleaseSelectionAccess(); }
        } else if(!Surface) {
            var Owner=Tree.Single(Feature=>Feature.Name=="LoftFeature"); var Data=Owner.GetDefinition() as ILoftFeatureData; Check(Data!=null && Data.AccessSelections(Document,null),"Access loft profiles");
            try {
                var Sources=Array(Data.Profiles);
                Reading["loft_controls"]=Row("profile_count",Data.GetProfileCount(),"source_equalities",Sources.Select(Item=>Profiles.Select(Profile=>app.IsSame(Item,Profile)).ToArray()).ToArray(),
                    "guide_count",Data.GetGuideCurvesCount(),"closed",Data.Close,"thin",Data.IsThinFeature(),"start_tangency",Data.StartTangencyType,"end_tangency",Data.EndTangencyType);
            } finally { Data.ReleaseSelectionAccess(); }
        }
        return Reading;
    }
}
