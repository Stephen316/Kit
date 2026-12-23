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
    const double NetBlendInactiveLength=-1;
    const double NetBlendTessellationFactor=0.0001;
    const short NetBlendThinWallType=(short)swThinWallType_e.swThinWallOneDirection;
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
        try {
            bool Warning;
            int Error=Feature.GetErrorCode2(out Warning);
            if(Error!=0 || Feature.IsSuppressed()) {
                Attempts.Add("Boundary definition handle has a native error or suppression; error="+Error+"; warning="+(Error!=0 && Warning));
                return null;
            }
        } catch(COMException Error) {
            Attempts.Add("Boundary definition handle state: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            return null;
        } catch(InvalidComObjectException Error) {
            Attempts.Add("Boundary definition handle state: "+Error.Message);
            return null;
        }
        foreach(var Reader in new Func<object>[]{Feature.GetDefinition,Feature.IGetDefinition}) {
            try {
                var Definition=Reader();
                var Data=Definition as IBoundaryBossFeatureData;
                if(Data!=null) return Data;
                Attempts.Add(Reader.Method.Name+": runtime_type="+(Definition==null?"null":Definition.GetType().FullName));
            } catch(COMException Error) {
                Attempts.Add(Reader.Method.Name+": "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            } catch(InvalidComObjectException Error) {
                Attempts.Add(Reader.Method.Name+": "+Error.Message);
            }
        }
        return null;
    }
    static KeyValuePair<string,Func<object>>[] BoundaryFeatureLookups(IPartDoc Part,int ID,IEnumerable<string> Names)
    {
        var Lookups=new List<KeyValuePair<string,Func<object>>>{
            new KeyValuePair<string,Func<object>>("IFeatureById",()=>Part.IFeatureById(ID)),
            new KeyValuePair<string,Func<object>>("FeatureById",()=>Part.FeatureById(ID))};
        foreach(var Name in Names.Where(Value=>!String.IsNullOrEmpty(Value)).Distinct()) {
            Lookups.Add(new KeyValuePair<string,Func<object>>("IFeatureByName: "+Name,()=>Part.IFeatureByName(Name)));
            Lookups.Add(new KeyValuePair<string,Func<object>>("FeatureByName: "+Name,()=>Part.FeatureByName(Name)));
        }
        return Lookups.ToArray();
    }
    static bool BoundaryFeatureMatchesSpecification(ISelectionMgr Selection,IFeature Feature,string Name,string Type,int SelectionType)
    {
        string CandidateName,CandidateType;
        int CandidateSelectionType;
        try {
            if(Selection.GetSelectByIdSpecification(Feature,out CandidateName,out CandidateType,out CandidateSelectionType))
                return CandidateName==Name && CandidateType==Type && CandidateSelectionType==SelectionType;
        } catch(COMException) { }
        CandidateName=Feature.GetNameForSelection(out CandidateType);
        return CandidateName==Name && CandidateType==Type;
    }
    static void RetainBoundarySelectionSpecifications(ISelectionMgr Selection,Dictionary<int,Tuple<object,Tuple<string,string,int>>> Captured,
        IEnumerable<BoundaryFeatureObservation> Candidates,List<BoundaryFeatureObservation> Selected,HashSet<int> Resolved,List<string> Attempts)
    {
        var Boundaries=Candidates.Where(Item=>IsBoundaryType(Item.Type)).Distinct().ToArray();
        foreach(var Slot in Captured) {
            if(Resolved.Contains(Slot.Key)) continue;
            var Specification=Slot.Value.Item2;
            if(Specification==null || String.IsNullOrEmpty(Specification.Item1) || String.IsNullOrEmpty(Specification.Item2)) continue;
            var Matches=new List<BoundaryFeatureObservation>();
            foreach(var Candidate in Boundaries) {
                if(Specification.Item3==(int)swSelectType_e.swSelBODYFEATURES && Specification.Item2=="BODYFEATURE"
                    && Candidate.Name==Specification.Item1) {
                    Matches.Add(Candidate);
                    continue;
                }
                try {
                    if(BoundaryFeatureMatchesSpecification(Selection,Candidate.Handle,Specification.Item1,Specification.Item2,Specification.Item3))
                        Matches.Add(Candidate);
                } catch(COMException Error) { Attempts.Add("Immediate boundary selection specification: "+Error.Message); }
                catch(InvalidComObjectException Error) { Attempts.Add("Immediate boundary selection specification: "+Error.Message); }
            }
            var Identities=Matches.Select(Item=>Item.ID).Distinct().ToArray();
            if(Identities.Length!=1) continue;
            Selected.Add(Matches[0]);
            Resolved.Add(Slot.Key);
            Attempts.Add("Immediate selection "+Slot.Key+" specification corroborated boundary identity: "+Identities[0]);
        }
    }
    static IFeature SelectedBoundaryFeature(IModelDoc2 Document,ISelectionMgr Selection,int Index,List<string> Attempts=null,Tuple<object,Tuple<string,string,int>> CapturedSelection=null,BoundaryFeatureObservation[] Inventory=null)
    {
        Attempts=Attempts??new List<string>();
        object Selected=CapturedSelection==null?null:CapturedSelection.Item1;
        try { if(CapturedSelection==null) Selected=Selection.GetSelectedObject6(Index,-1); }
        catch(COMException Error) { Attempts.Add("Selected boundary object: "+Error.Message); }
        catch(InvalidComObjectException Error) { Attempts.Add("Selected boundary object: "+Error.Message); }
        var Feature=Selected as IFeature;
        try { if(Feature!=null && IsBoundaryFeature(Feature)) return Feature; }
        catch(COMException Error) { Attempts.Add("Selected boundary type: "+Error.Message); }
        catch(InvalidComObjectException Error) { Attempts.Add("Selected boundary type: "+Error.Message); }
        try {
            var Reference=BoundaryPersistentReference(Document,Selected);
            var Resolved=ResolveBoundaryPersistentReference(Document,Reference) as IFeature;
            if(Resolved!=null && IsBoundaryFeature(Resolved)) return Resolved;
        } catch(COMException Error) { Attempts.Add("Selected boundary persistent reference: "+Error.Message); }
        catch(InvalidComObjectException Error) { Attempts.Add("Selected boundary persistent reference: "+Error.Message); }
        try {
            var Specification=CapturedSelection==null?NetBlendSelectionSpecification(Selection,Index):CapturedSelection.Item2;
            if(Specification!=null && !String.IsNullOrEmpty(Specification.Item1) && !String.IsNullOrEmpty(Specification.Item2)) {
                string Name=Specification.Item1, Type=Specification.Item2;
                int SelectionType=Specification.Item3;
                Attempts.Add("Boundary selection specification: name="+Name+"; type="+Type+"; selection_type="+SelectionType);
                var Part=NativeCast<IPartDoc>(Document);
                foreach(var Lookup in new Func<object>[]{()=>Part.IFeatureByName(Name),()=>Part.FeatureByName(Name)}) {
                    try {
                        var Named=Lookup() as IFeature;
                        if(Named==null || !IsBoundaryFeature(Named)) continue;
                        if(BoundaryFeatureMatchesSpecification(Selection,Named,Name,Type,SelectionType)) return Named;
                    } catch(COMException Error) { Attempts.Add("Selected boundary name lookup: "+Error.Message); }
                }
                var Matches=new List<BoundaryFeatureObservation>();
                foreach(var Candidate in (Inventory??BoundaryFeatureSnapshot(Document,Attempts,RequireInventory:false))
                    .Where(Item=>IsBoundaryType(Item.Type)).GroupBy(Item=>Item.Handle).Select(Group=>Group.First())) {
                    try {
                        if((Candidate.SelectionName==Name && Candidate.SelectionType==Type)
                            || BoundaryFeatureMatchesSpecification(Selection,Candidate.Handle,Name,Type,SelectionType))
                            Matches.Add(Candidate);
                    } catch(COMException Error) { Attempts.Add("Boundary selection specification lookup: "+Error.Message); }
                    catch(InvalidComObjectException Error) { Attempts.Add("Boundary selection specification lookup: "+Error.Message); }
                }
                var Identities=Matches.Select(Item=>Item.ID).Distinct().ToArray();
                Attempts.Add("Boundary selection specification matched feature IDs: "+Json.Serialize(Identities));
                if(Identities.Length==1) return Matches[0].Handle;
            }
        } catch(COMException Error) { Attempts.Add("Boundary selection specification: "+Error.Message); }
        var Face=Selected as IFace2;
        if(Face==null) return null;
        try {
            Feature=Face.IGetFeature();
            if(Feature!=null && IsBoundaryFeature(Feature)) return Feature;
        } catch(COMException) { }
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
        string State="name="+Feature.Name+"; type="+Feature.GetTypeName2()+": "+Context;
        var Attempts=Diagnostics??new List<string>();
        var Data=ReadBoundaryDefinition(Feature,Attempts);
        if(Data!=null) return Data;

        int ID=Feature.GetID();
        string FeatureType=Feature.GetTypeName2();
        var Names=new List<string>{Feature.Name};
        var PersistentReference=BoundaryPersistentReference(Document,Feature);
        var Manager=NativeCast<ISelectionMgr>(Document.SelectionManager);
        int SelectedCount=0;
        try { SelectedCount=Manager.GetSelectedObjectCount2(-1); }
        catch(COMException SelectionError) {
            Attempts.Add("Existing selection count: "+SelectionError.Message+" (HRESULT="+SelectionError.ErrorCode+")");
        }
        for(int Index=1;Index<=SelectedCount;Index++) {
            try {
                var Selected=SelectedBoundaryFeature(Document,Manager,Index,Attempts);
                if(Selected==null || Selected.GetID()!=ID || Selected.GetTypeName2()!=FeatureType) continue;
                Attempts.Add("Existing selection: matched native feature identity");
                Data=ReadBoundaryDefinition(Selected,Attempts);
                if(Data!=null) { Feature=Selected; return Data; }
                Names.Add(Selected.Name);
            } catch(COMException SelectionError) {
                Attempts.Add("Existing selection: "+SelectionError.Message+" (HRESULT="+SelectionError.ErrorCode+")");
            }
        }
        var Original=Feature;
        foreach(var Select in new[]{
            new { Silent=false, Apply=(Func<bool>)(()=> {
                string SelectionType;
                string SelectionName=Original.GetNameForSelection(out SelectionType);
                return !String.IsNullOrEmpty(SelectionName) && !String.IsNullOrEmpty(SelectionType)
                    && Document.Extension.SelectByID2(SelectionName,SelectionType,0,0,0,false,0,null,0);
            }) },
            new { Silent=false, Apply=(Func<bool>)(()=>Document.Extension.SelectByID2(Original.Name,"BODYFEATURE",0,0,0,false,0,null,0)) },
            new { Silent=false, Apply=(Func<bool>)(()=>Original.Select2(false,0)) },
            new { Silent=true, Apply=(Func<bool>)(()=>Manager.AddSelectionListObject(Original,Manager.CreateSelectData())) }}) {
            if(Select.Silent) Manager.SuspendSelectionList();
            else Document.ClearSelection2(true);
            try {
                if(!Select.Apply() || Manager.GetSelectedObjectCount2(-1)!=1) {
                    Attempts.Add("Boundary reselection did not produce one selected object");
                    continue;
                }
                var Selected=ResolveReselectedBoundary(Document,Manager,Original,ID,Attempts);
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
            } catch(InvalidComObjectException SelectionError) {
                Attempts.Add(SelectionError.Message);
            } finally {
                if(Select.Silent) Manager.ResumeSelectionList2(false);
                else Document.ClearSelection2(true);
            }
        }
        try {
            foreach(var Observation in BoundaryFeatureSnapshot(Document,Attempts,RequireInventory:false)) {
                try {
                    var Candidate=Observation.Handle;
                    if(Observation.ID!=ID || Observation.Type!=FeatureType) continue;
                    Names.Add(Observation.Name);
                    if(ReferenceEquals(Candidate,Feature)) continue;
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
        var Lookups=BoundaryFeatureLookups(Part,ID,Names).ToList();
        if(PersistentReference!=null)
            Lookups.Insert(0,new KeyValuePair<string,Func<object>>("Persistent boundary definition reference",()=>ResolveBoundaryPersistentReference(Document,PersistentReference)));
        foreach(var Lookup in Lookups.Concat(BoundaryLiveFeatureLookups(Document,ID,Attempts))) {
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
            } catch(InvalidComObjectException LookupError) {
                Attempts.Add(Lookup.Key+": "+LookupError.Message);
            }
        }
        if(!AllowUnavailable) Check(Data!=null,"Boundary definition lacks IBoundaryBossFeatureData; attempts="+Json.Serialize(Attempts)+"; "+State);
        return Data;
    }
    static void CollectBoundaryTreeFeatures(ITreeControlItem Node,List<IFeature> Result,List<string> Attempts)
    {
        for(var Item=Node;Item!=null;Item=Item.GetNext()) {
            try {
                if(Item.ObjectType==(int)swTreeControlItemType_e.swFeatureManagerItem_Feature) {
                    var Feature=Item.Object as IFeature;
                    if(Feature!=null) Result.Add(Feature);
                }
            } catch(COMException Error) { Attempts.Add("FeatureManager tree item: "+Error.Message+" (HRESULT="+Error.ErrorCode+")"); }
            catch(InvalidComObjectException Error) { Attempts.Add("FeatureManager tree item: "+Error.Message); }
            CollectBoundaryTreeFeatures(Item.GetFirstChild(),Result,Attempts);
        }
    }
    static IEnumerable<IFeature> BoundaryTreeFeatureHandles(IModelDoc2 Document,List<string> Attempts)
    {
        var Result=new List<IFeature>();
        foreach(var Pane in new[]{swFeatMgrPane_e.swFeatMgrPaneBottom,swFeatMgrPane_e.swFeatMgrPaneTop}) {
            try {
                var Root=Document.FeatureManager.GetFeatureTreeRootItem2((int)Pane);
                if(Root!=null) CollectBoundaryTreeFeatures(Root.GetFirstChild(),Result,Attempts);
            } catch(COMException Error) { Attempts.Add("FeatureManager tree "+Pane+": "+Error.Message+" (HRESULT="+Error.ErrorCode+")"); }
            catch(InvalidComObjectException Error) { Attempts.Add("FeatureManager tree "+Pane+": "+Error.Message); }
        }
        return Result;
    }
    static bool CollectBoundaryFeatureObservations(IModelDoc2 Document,List<BoundaryFeatureObservation> Result,List<string> Attempts,string Source,Func<IEnumerable<IFeature>> Read,bool CaptureReference=false)
    {
        try {
            bool Complete=true, Found=false;
            foreach(var Handle in Read()) {
                Found=true;
                if(Handle==null) {
                    Attempts.Add(Source+": null feature handle");
                    Complete=false;
                    continue;
                }
                var Observation=ObserveBoundaryFeature(Document,Handle,Attempts,CaptureReference);
                if(Observation==null) {
                    Attempts.Add(Source+": unreadable feature identity");
                    Complete=false;
                } else Result.Add(Observation);
            }
            return Complete && Found;
        } catch(COMException Error) {
            Attempts.Add(Source+": "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            return false;
        } catch(InvalidCastException Error) {
            Attempts.Add(Source+": "+Error.Message);
            return false;
        } catch(InvalidComObjectException Error) {
            Attempts.Add(Source+": "+Error.Message);
            return false;
        } catch(InvalidOperationException Error) {
            Attempts.Add(Source+": "+Error.Message);
            return false;
        }
    }
    static IEnumerable<IFeature> BoundaryModelFeatureHandles(IFeature First,bool SubFeatures,HashSet<int> Seen,bool Typed,bool IncludeChildren=true)
    {
        var Siblings=new HashSet<int>();
        for(var Feature=First;Feature!=null;Feature=Typed
            ?(SubFeatures?Feature.IGetNextSubFeature():Feature.IGetNextFeature())
            :(IFeature)(SubFeatures?Feature.GetNextSubFeature():Feature.GetNextFeature())) {
            int ID=Feature.GetID();
            if(!Siblings.Add(ID)) throw new InvalidOperationException("Repeated native feature ID in boundary inventory traversal: "+ID);
            if(!Seen.Add(ID)) continue;
            yield return Feature;
            if(!IncludeChildren) continue;
            var FirstChild=Typed?Feature.IGetFirstSubFeature():(IFeature)Feature.GetFirstSubFeature();
            foreach(var Child in BoundaryModelFeatureHandles(FirstChild,true,Seen,Typed))
                yield return Child;
        }
    }
    static BoundaryFeatureObservation[] BoundaryLastFeature(IModelDoc2 Document,List<string> Attempts,bool CaptureReferences)
    {
        var Last=new List<BoundaryFeatureObservation>();
        CollectBoundaryFeatureObservations(Document,Last,Attempts,"GetLastFeatureAdded",()=> {
            var Feature=Document.Extension.GetLastFeatureAdded();
            return Feature==null?new IFeature[0]:new IFeature[]{Feature};
        },CaptureReferences);
        return Last.ToArray();
    }
    BoundaryFeatureObservation SelectInsertedBoundaryByName(IModelDoc2 Document,string Name,string ExpectedType,HashSet<int> Before,List<string> Attempts,BoundaryFeatureObservation[] Inventory=null)
    {
        if(String.IsNullOrEmpty(Name)) return null;
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        try {
            Document.ClearSelection2(true);
            if(Selection.EnableContourSelection) Selection.EnableContourSelection=false;
            if(!Document.Extension.SelectByID2(Name,"BODYFEATURE",0,0,0,false,0,null,0)
                || Selection.GetSelectedObjectCount2(-1)!=1) return null;
            var Feature=SelectedBoundaryFeature(Document,Selection,1,Attempts,Inventory:Inventory);
            var Observed=ObserveBoundaryFeature(Document,Feature,Attempts,false);
            if(Observed==null || Observed.Name!=Name || Observed.Type!=ExpectedType || Before.Contains(Observed.ID)) return null;
            Attempts.Add("BODYFEATURE selection recovered insertion identity: "+Observed.ID+"; name="+Name);
            return Observed;
        } catch(COMException Error) {
            Attempts.Add("BODYFEATURE selection: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            return null;
        } catch(InvalidComObjectException Error) {
            Attempts.Add("BODYFEATURE selection: "+Error.Message);
            return null;
        }
    }
    BoundaryFeatureObservation[] BoundaryNotifiedFeatures(IModelDoc2 Document,IEnumerable<string> Names,HashSet<int> Before,List<string> Attempts)
    {
        var Part=NativeCast<IPartDoc>(Document);
        var Result=new List<BoundaryFeatureObservation>();
        foreach(var Name in Names.Distinct()) {
            var Observed=new List<BoundaryFeatureObservation>();
            CollectBoundaryFeatureObservations(Document,Observed,Attempts,"Notified feature (typed): "+Name,()=>new[]{Part.IFeatureByName(Name)},true);
            CollectBoundaryFeatureObservations(Document,Observed,Attempts,"Notified feature (automation): "+Name,()=>new[]{Part.FeatureByName(Name) as IFeature},true);
            if(!Observed.Any(Item=>Item.Name==Name)) {
                try {
                    var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
                    if(Document.Extension.SelectByID2(Name,"BODYFEATURE",0,0,0,false,0,null,0)
                        && Selection.GetSelectedObjectCount2(-1)==1) {
                        var Feature=SelectedBoundaryFeature(Document,Selection,1,Attempts);
                        var Observation=ObserveBoundaryFeature(Document,Feature,Attempts,true);
                        if(Observation!=null) Observed.Add(Observation);
                    }
                } catch(COMException Error) { Attempts.Add("Notified feature selection: "+Error.Message); }
                catch(InvalidComObjectException Error) { Attempts.Add("Notified feature selection: "+Error.Message); }
            }
            Result.AddRange(Observed.Where(Item=>Item.Name==Name && IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)));
        }
        return Result.ToArray();
    }
    static BoundaryFeatureObservation[] BoundaryProfileDependencies(IModelDoc2 Document,IEnumerable<IFeature> Profiles,List<string> Attempts,bool CaptureReferences)
    {
        var Result=new List<BoundaryFeatureObservation>();
        foreach(var Profile in Profiles.Distinct()) {
            CollectBoundaryFeatureObservations(Document,Result,Attempts,"Profile owner feature",()=> {
                var Owner=Profile.GetOwnerFeature();
                return Owner==null?new IFeature[0]:new[]{Owner};
            },CaptureReferences);
            CollectBoundaryFeatureObservations(Document,Result,Attempts,"Profile child features",()=>
                Array(Profile.GetChildren()).Select(Item=>Item as IFeature),CaptureReferences);
        }
        return Result.ToArray();
    }
    static IEnumerable<KeyValuePair<string,Func<object>>> BoundaryDependencyLookups(IModelDoc2 Document,KeyValuePair<int,IFeature>[] Profiles,int ID,string Type,List<string> Attempts)
    {
        var Part=NativeCast<IPartDoc>(Document);
        var SeenProfiles=new HashSet<IFeature>();
        var SeenBoundaries=new HashSet<IFeature>();
        foreach(var Profile in Profiles) {
            var Lookups=new[]{new KeyValuePair<string,Func<object>>("Retained profile handle",()=>Profile.Value)}
                .Concat(BoundaryFeatureLookups(Part,Profile.Key,new string[0]))
                .Concat(BoundaryLiveFeatureLookups(Document,Profile.Key,Attempts));
            foreach(var Lookup in Lookups) {
                IFeature Handle;
                try {
                    Handle=Lookup.Value() as IFeature;
                    if(Handle==null || Handle.GetID()!=Profile.Key || !SeenProfiles.Add(Handle)) continue;
                } catch(COMException Error) {
                    Attempts.Add(Lookup.Key+" profile identity: "+Error.Message);
                    continue;
                } catch(InvalidComObjectException Error) {
                    Attempts.Add(Lookup.Key+" profile identity: "+Error.Message);
                    continue;
                }
                foreach(var Candidate in BoundaryProfileDependencies(Document,new[]{Handle},Attempts,false)) {
                    if(Candidate.ID!=ID || Candidate.Type!=Type || !SeenBoundaries.Add(Candidate.Handle)) continue;
                    yield return new KeyValuePair<string,Func<object>>("Profile dependency: "+Profile.Key+" via "+Lookup.Key,()=>Candidate.Handle);
                }
            }
        }
    }
    static bool BoundaryProfileDependenciesMatch(IModelDoc2 Document,IFeature Feature,KeyValuePair<int,IFeature>[] Profiles,List<string> Attempts)
    {
        int ID=Feature.GetID();
        string Type=Feature.GetTypeName2();
        var Parents=new HashSet<int>();
        try {
            foreach(var Parent in Array(Feature.GetParents()).OfType<IFeature>()) {
                try { Parents.Add(Parent.GetID()); }
                catch(COMException Error) { Attempts.Add("Boundary parent identity: "+Error.Message); }
                catch(InvalidComObjectException Error) { Attempts.Add("Boundary parent identity: "+Error.Message); }
            }
        } catch(COMException Error) { Attempts.Add("Boundary parent inventory: "+Error.Message); }
        catch(InvalidComObjectException Error) { Attempts.Add("Boundary parent inventory: "+Error.Message); }
        var OwnedProfiles=new HashSet<int>();
        if(Profiles.Any(Profile=>!Parents.Contains(Profile.Key))) {
            foreach(bool Typed in new[]{true,false}) {
                try {
                    var Seen=new HashSet<int>();
                    for(var Child=Typed?Feature.IGetFirstSubFeature():Feature.GetFirstSubFeature() as IFeature;
                        Child!=null;Child=Typed?Child.IGetNextSubFeature():Child.GetNextSubFeature() as IFeature) {
                        int ChildID=Child.GetID();
                        if(!Seen.Add(ChildID)) {
                            Attempts.Add("Repeated native boundary subfeature ID: "+ChildID);
                            break;
                        }
                        if(Profiles.Any(Profile=>Profile.Key==ChildID) && OwnedProfiles.Add(ChildID))
                            Attempts.Add("Boundary owns requested native profile subfeature: "+ChildID);
                    }
                } catch(COMException Error) { Attempts.Add("Boundary subfeature inventory: "+Error.Message); }
                catch(InvalidComObjectException Error) { Attempts.Add("Boundary subfeature inventory: "+Error.Message); }
                if(Profiles.All(Profile=>Parents.Contains(Profile.Key) || OwnedProfiles.Contains(Profile.Key))) break;
            }
        }
        foreach(var Profile in Profiles) {
            if(Parents.Contains(Profile.Key) || OwnedProfiles.Contains(Profile.Key)) continue;
            var Dependency=BoundaryDependencyLookups(Document,new[]{Profile},ID,Type,Attempts).FirstOrDefault();
            if(Dependency.Value==null) {
                Attempts.Add("Missing native boundary profile dependency: "+Profile.Key+"; direct parents="+Json.Serialize(Parents.ToArray())
                    +"; owned profiles="+Json.Serialize(OwnedProfiles.ToArray()));
                return false;
            }
            Attempts.Add(Dependency.Key+": corroborated boundary profile dependency for feature "+ID);
        }
        return true;
    }
    static string[] MeasureBoundaryProfileDependencies(IModelDoc2 Document,IFeature Owner,BoundaryProfileIdentity[] Profiles,List<string> Attempts)
    {
        return Profiles.Where(Profile=>BoundaryProfileDependenciesMatch(Document,Owner,
            new[]{new KeyValuePair<int,IFeature>(Profile.ID,Profile.Handle)},Attempts))
            .Select(Profile=>Profile.Name).ToArray();
    }
    static BoundaryFeatureObservation[] BoundaryFeatureSnapshot(IModelDoc2 Document,List<string> Attempts,bool RequireInventory=true,bool CaptureReferences=false,KeyValuePair<int,IFeature>[] Profiles=null)
    {
        bool CompleteInventory;
        return BoundaryFeatureSnapshot(Document,Attempts,out CompleteInventory,RequireInventory,CaptureReferences,Profiles);
    }
    static bool CompleteBoundaryInventory(List<BoundaryFeatureObservation> Features,KeyValuePair<int,IFeature>[] Profiles,int? Count)
    {
        var Identities=Features.GroupBy(Item=>Item.ID).ToDictionary(Group=>Group.Key,Group=>Group.Select(Item=>Item.Type).Distinct().ToArray());
        return Count.HasValue && Identities.Count==Count.Value
            && Identities.Values.All(Types=>Types.Length==1)
            && (Profiles==null || Profiles.All(Profile=>Identities.ContainsKey(Profile.Key)));
    }
    static bool RetainsExistingBoundaries(IEnumerable<BoundaryFeatureObservation> Before,IEnumerable<BoundaryFeatureObservation> After)
    {
        var Current=new HashSet<Tuple<int,string>>(After.Where(Item=>IsBoundaryType(Item.Type)).Select(Item=>Tuple.Create(Item.ID,Item.Type)));
        return Before.Where(Item=>IsBoundaryType(Item.Type)).All(Item=>Current.Contains(Tuple.Create(Item.ID,Item.Type)));
    }
    static bool CollectTopLevelBoundaryInventory(IModelDoc2 Document,List<BoundaryFeatureObservation> Result,List<string> Attempts)
    {
        try {
            var Manager=Document.FeatureManager;
            int Count=Manager.GetFeatureCount(true);
            foreach(var Lookup in new[]{
                new KeyValuePair<string,Func<IEnumerable<IFeature>>>("Top-level GetFeatures",()=>
                    Array(Manager.GetFeatures(true)).Select(Item=>Item as IFeature)),
                new KeyValuePair<string,Func<IEnumerable<IFeature>>>("Top-level typed traversal",()=>
                    BoundaryModelFeatureHandles(Document.IFirstFeature(),false,new HashSet<int>(),true,IncludeChildren:false)),
                new KeyValuePair<string,Func<IEnumerable<IFeature>>>("Top-level automation traversal",()=>
                    BoundaryModelFeatureHandles(Document.FirstFeature() as IFeature,false,new HashSet<int>(),false,IncludeChildren:false))}) {
                var Inventory=new List<BoundaryFeatureObservation>();
                bool Read=CollectBoundaryFeatureObservations(Document,Inventory,Attempts,Lookup.Key,Lookup.Value,false);
                Result.AddRange(Inventory);
                if(Read && CompleteBoundaryInventory(Inventory,null,Count)
                    && CompleteBoundaryInventory(Result,null,Count)) return true;
            }
        } catch(COMException Error) { Attempts.Add("Top-level inventory count: "+Error.Message); }
        catch(InvalidComObjectException Error) { Attempts.Add("Top-level inventory count: "+Error.Message); }
        return false;
    }
    static BoundaryFeatureObservation[] BoundaryFeatureSnapshot(IModelDoc2 Document,List<string> Attempts,out bool CompleteInventory,bool RequireInventory=true,bool CaptureReferences=false,KeyValuePair<int,IFeature>[] Profiles=null,BoundaryFeatureObservation[] Immediate=null)
    {
        CompleteInventory=false;
        var Result=new List<BoundaryFeatureObservation>();
        bool Enumerated=CollectBoundaryFeatureObservations(Document,Result,Attempts,"GetFeatures",()=>Array(Document.FeatureManager.GetFeatures(false)).Select(Item=>Item as IFeature),CaptureReferences);
        int? AllCount=null;
        try { AllCount=Document.FeatureManager.GetFeatureCount(false); }
        catch(COMException Error) { Attempts.Add("GetFeatureCount: "+Error.Message+" (HRESULT="+Error.ErrorCode+")"); }
        catch(InvalidComObjectException Error) { Attempts.Add("GetFeatureCount: "+Error.Message); }
        bool LiveComplete=Enumerated && CompleteBoundaryInventory(Result,Profiles,AllCount);
        if(Immediate!=null) Result.AddRange(Immediate);
        if(LiveComplete) {
            CompleteInventory=CompleteBoundaryInventory(Result,Profiles,AllCount);
            Attempts.Add(CompleteInventory
                ?"GetFeatures: complete live inventory confirmed by count and requested profile identities"
                :"GetFeatures: count-confirmed live inventory conflicts with retained feature identities");
            return Result.ToArray();
        }
        if(Immediate!=null && CompleteBoundaryInventory(Result,Profiles,AllCount)) {
            CompleteInventory=true;
            Attempts.Add("Retained live observations completed the count-confirmed feature identities");
            return Result.ToArray();
        }
        Result.AddRange(BoundaryLastFeature(Document,Attempts,CaptureReferences));
        if(CompleteBoundaryInventory(Result,Profiles,AllCount)) {
            CompleteInventory=true;
            Attempts.Add("GetFeatures: complete all-feature inventory confirmed by count and available profile and last-added identities");
            return Result.ToArray();
        }
        Attempts.Add("GetFeatureCount: all="+(AllCount.HasValue?AllCount.Value.ToString():"unavailable")+" observed="+Result.Select(Item=>Item.ID).Distinct().Count());
        CollectBoundaryFeatureObservations(Document,Result,Attempts,"GetFeatures (top level)",()=>Array(Document.FeatureManager.GetFeatures(true)).Select(Item=>Item as IFeature),CaptureReferences);
        if(CompleteBoundaryInventory(Result,Profiles,AllCount)) {
            CompleteInventory=true;
            Attempts.Add("Top-level inventory completed the count-confirmed feature identities");
            return Result.ToArray();
        }
        var DependencyHandles=new HashSet<IFeature>();
        foreach(var Profile in Profiles??new KeyValuePair<int,IFeature>[0]) {
            var Handles=Result.Where(Item=>Item.ID==Profile.Key).Select(Item=>Item.Handle)
                .Concat(new[]{Profile.Value}).Where(DependencyHandles.Add).ToArray();
            Result.AddRange(BoundaryProfileDependencies(Document,Handles,Attempts,CaptureReferences));
            if(CompleteBoundaryInventory(Result,Profiles,AllCount)) {
                CompleteInventory=true;
                Attempts.Add("Profile dependencies completed the count-confirmed feature identities");
                return Result.ToArray();
            }
        }
        bool Traversed=false;
        foreach(var Traversal in BoundaryFeatureTraversals(Document)) {
            bool Read=CollectBoundaryFeatureObservations(Document,Result,Attempts,Traversal.Key,Traversal.Value,CaptureReferences);
            Traversed|=Read;
            if(CompleteBoundaryInventory(Result,Profiles,AllCount)) {
                CompleteInventory=true;
                Attempts.Add(Traversal.Key+": complete inventory confirmed by count and available profile and last-added identities");
                return Result.ToArray();
            }
        }
        CollectBoundaryFeatureObservations(Document,Result,Attempts,"FeatureManager tree",()=>BoundaryTreeFeatureHandles(Document,Attempts),CaptureReferences);
        if(CompleteBoundaryInventory(Result,Profiles,AllCount)) {
            CompleteInventory=true;
            Attempts.Add("FeatureManager tree completed the count-confirmed feature identities");
            return Result.ToArray();
        }
        foreach(var Profile in Profiles??new KeyValuePair<int,IFeature>[0]) {
            var Handles=Result.Where(Item=>Item.ID==Profile.Key).Select(Item=>Item.Handle).Where(DependencyHandles.Add).ToArray();
            Result.AddRange(BoundaryProfileDependencies(Document,Handles,Attempts,CaptureReferences));
            if(CompleteBoundaryInventory(Result,Profiles,AllCount)) {
                CompleteInventory=true;
                Attempts.Add("Recovered profile dependencies completed the count-confirmed feature identities");
                return Result.ToArray();
            }
        }
        CollectBoundaryFeatureObservations(Document,Result,Attempts,"Reverse feature traversal",()=>BoundaryReverseFeatureHandles(Document,Attempts),CaptureReferences);
        if(CompleteBoundaryInventory(Result,Profiles,AllCount)) {
            CompleteInventory=true;
            Attempts.Add("Reverse traversal completed the count-confirmed feature identities");
            return Result.ToArray();
        }
        foreach(var BodyType in new[]{swBodyType_e.swSolidBody,swBodyType_e.swSheetBody}) {
            CollectBoundaryFeatureObservations(Document,Result,Attempts,BodyType+" face owners",()=>
                BoundaryFaceFeatureHandles(Document,BodyType,Attempts),CaptureReferences);
            if(CompleteBoundaryInventory(Result,Profiles,AllCount)) {
                CompleteInventory=true;
                Attempts.Add(BodyType+" face owners completed the count-confirmed feature identities");
                return Result.ToArray();
            }
        }
        if(RequireInventory) Check(Traversed || Enumerated,"Cannot establish boundary feature inventory; attempts="+Json.Serialize(Attempts));
        return Result.ToArray();
    }
    static IEnumerable<IFeature> BoundaryFaceFeatureHandles(IModelDoc2 Document,swBodyType_e BodyType,List<string> Attempts)
    {
        var Part=NativeCast<IPartDoc>(Document);
        foreach(var Body in Array(Part.GetBodies2((int)BodyType,false)).OfType<IBody2>()) {
            object[] Faces;
            try { Faces=Array(Body.GetFaces()); }
            catch(COMException Error) {
                Attempts.Add(BodyType+" face inventory: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
                continue;
            }
            foreach(var Face in Faces.OfType<IFace2>()) {
                IFeature Owner=null;
                try { Owner=Face.IGetFeature(); }
                catch(COMException Error) { Attempts.Add("Typed face owner: "+Error.Message+" (HRESULT="+Error.ErrorCode+")"); }
                if(Owner==null) {
                    try { Owner=Face.GetFeature() as IFeature; }
                    catch(COMException Error) { Attempts.Add("Automation face owner: "+Error.Message+" (HRESULT="+Error.ErrorCode+")"); }
                }
                if(Owner!=null) yield return Owner;
            }
        }
    }
    static IEnumerable<IFeature> BoundaryReverseFeatureHandles(IModelDoc2 Document,List<string> Attempts,int MaxPositions=int.MaxValue)
    {
        int Count;
        try {
            Count=Document.GetFeatureCount();
        } catch(COMException Error) {
            Attempts.Add("Reverse feature count: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            Count=0;
        } catch(InvalidComObjectException Error) {
            Attempts.Add("Reverse feature count: "+Error.Message);
            Count=0;
        }
        var Readers=new[]{
            new KeyValuePair<string,Func<int,object>>("IFeatureByPositionReverse",Index=>Document.IFeatureByPositionReverse(Index)),
            new KeyValuePair<string,Func<int,object>>("FeatureByPositionReverse",Document.FeatureByPositionReverse)};
        for(int Position=0;Position<Math.Min(Count,MaxPositions);Position++) {
            foreach(var Read in Readers) {
                IFeature Feature=null;
                try {
                    Feature=Read.Value(Position) as IFeature;
                } catch(COMException Error) {
                    Attempts.Add(Read.Key+" at position "+Position+": "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
                } catch(InvalidComObjectException Error) {
                    Attempts.Add(Read.Key+" at position "+Position+": "+Error.Message);
                }
                if(Feature!=null) yield return Feature;
            }
        }
    }
    static IEnumerable<KeyValuePair<string,Func<object>>> BoundaryLiveFeatureLookups(IModelDoc2 Document,int ID,List<string> Attempts)
    {
        var Inventory=new List<BoundaryFeatureObservation>();
        CollectBoundaryFeatureObservations(Document,Inventory,Attempts,"Live GetFeatures",()=>
            Array(Document.FeatureManager.GetFeatures(false)).Select(Item=>Item as IFeature));
        foreach(var Observation in Inventory.Where(Item=>Item.ID==ID))
            yield return new KeyValuePair<string,Func<object>>("Live feature inventory",()=>Observation.Handle);
        foreach(var Observation in BoundaryLastFeature(Document,Attempts,false)) {
            if(Observation.ID==ID)
                yield return new KeyValuePair<string,Func<object>>("Live last-added feature",()=>Observation.Handle);
        }
        foreach(var Handle in BoundaryReverseFeatureHandles(Document,Attempts)) {
            int? ObservedID=null;
            try { ObservedID=Handle.GetID(); }
            catch(COMException Error) { Attempts.Add("Reverse feature identity: "+Error.Message); }
            catch(InvalidComObjectException Error) { Attempts.Add("Reverse feature identity: "+Error.Message); }
            if(ObservedID==ID)
                yield return new KeyValuePair<string,Func<object>>("Live reverse-position feature",()=>Handle);
        }
        foreach(var Traversal in BoundaryFeatureTraversals(Document)) {
            var Observations=new List<BoundaryFeatureObservation>();
            CollectBoundaryFeatureObservations(Document,Observations,Attempts,Traversal.Key,Traversal.Value);
            foreach(var Observation in Observations.Where(Item=>Item.ID==ID))
                yield return new KeyValuePair<string,Func<object>>(Traversal.Key,()=>Observation.Handle);
        }
        foreach(var Handle in BoundaryTreeFeatureHandles(Document,Attempts).Distinct()) {
            int? ObservedID=null;
            try { ObservedID=Handle.GetID(); }
            catch(COMException Error) { Attempts.Add("FeatureManager tree feature identity: "+Error.Message); }
            catch(InvalidComObjectException Error) { Attempts.Add("FeatureManager tree feature identity: "+Error.Message); }
            if(ObservedID==ID)
                yield return new KeyValuePair<string,Func<object>>("Live FeatureManager tree feature",()=>Handle);
        }
    }
    static KeyValuePair<string,Func<IEnumerable<IFeature>>>[] BoundaryFeatureTraversals(IModelDoc2 Document)
    {
        var Part=NativeCast<IPartDoc>(Document);
        return new[]{
            new KeyValuePair<string,Func<IEnumerable<IFeature>>>("Typed feature traversal",()=>BoundaryModelFeatureHandles(Document.IFirstFeature(),false,new HashSet<int>(),true)),
            new KeyValuePair<string,Func<IEnumerable<IFeature>>>("Automation feature traversal",()=>BoundaryModelFeatureHandles((IFeature)Document.FirstFeature(),false,new HashSet<int>(),false)),
            new KeyValuePair<string,Func<IEnumerable<IFeature>>>("Typed part feature traversal",()=>BoundaryModelFeatureHandles(Part.IFirstFeature(),false,new HashSet<int>(),true)),
            new KeyValuePair<string,Func<IEnumerable<IFeature>>>("Automation part feature traversal",()=>BoundaryModelFeatureHandles((IFeature)Part.FirstFeature(),false,new HashSet<int>(),false))};
    }
    sealed class BoundaryFeatureObservation
    {
        public readonly IFeature Handle;
        public readonly int ID;
        public readonly string Type;
        public readonly string Name;
        public readonly byte[] Reference;
        public readonly string SelectionName;
        public readonly string SelectionType;

        public BoundaryFeatureObservation(IModelDoc2 Document,IFeature Feature,List<string> Attempts,bool CaptureReference)
        {
            Handle=Feature;
            ID=Feature.GetID();
            Type=Feature.GetTypeName2();
            try { Name=Feature.Name; }
            catch(COMException Error) { Attempts.Add("Boundary feature name: "+Error.Message); }
            catch(InvalidComObjectException Error) { Attempts.Add("Boundary feature name: "+Error.Message); }
            if(CaptureReference && IsBoundaryType(Type)) {
                Reference=BoundaryPersistentReference(Document,Feature);
                try { SelectionName=Feature.GetNameForSelection(out SelectionType); }
                catch(COMException Error) { Attempts.Add("Boundary selection specification: "+Error.Message); }
                catch(InvalidComObjectException Error) { Attempts.Add("Boundary selection specification: "+Error.Message); }
            }
        }
    }
    static BoundaryFeatureObservation ObserveBoundaryFeature(IModelDoc2 Document,IFeature Feature,List<string> Attempts,bool CaptureReference)
    {
        if(Feature==null) return null;
        try { return new BoundaryFeatureObservation(Document,Feature,Attempts,CaptureReference); }
        catch(COMException Error) {
            Attempts.Add("Boundary feature identity: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            return null;
        } catch(InvalidComObjectException Error) {
            Attempts.Add("Boundary feature identity: "+Error.Message);
            return null;
        }
    }
    static BoundaryFeatureObservation RefreshBoundaryReference(IModelDoc2 Document,BoundaryFeatureObservation Original,List<string> Attempts)
    {
        if(Original.Reference!=null) return Original;
        var Current=ObserveBoundaryFeature(Document,Original.Handle,Attempts,true);
        if(Current!=null && Current.ID==Original.ID && Current.Type==Original.Type)
            return Current.Reference!=null || (!String.IsNullOrEmpty(Current.SelectionName)
                && !String.IsNullOrEmpty(Current.SelectionType) && !String.IsNullOrEmpty(Current.Name)
                && (String.IsNullOrEmpty(Original.SelectionName) || String.IsNullOrEmpty(Original.SelectionType)))?Current:Original;
        Attempts.Add("Boundary reference refresh did not retain observed identity: "+Original.ID+"; type="+Original.Type);
        return Original;
    }
    static object[] BoundaryFeatureInventory(BoundaryFeatureObservation[] Observations)
    {
        return Observations.GroupBy(Item=>new { Item.ID,Item.Type })
            .Select(Group=>Row("id",Group.Key.ID,"name",Group.Select(Item=>Item.Name).FirstOrDefault(Name=>!String.IsNullOrEmpty(Name)),"type",Group.Key.Type)).ToArray();
    }
    bool BoundarySelectedFaceBelongsTo(IModelDoc2 Document,ISelectionMgr Selection,IFeature Feature,int Index=1)
    {
        return BoundaryFaceBelongsTo(Document,Selection.GetSelectedObject6(Index,-1) as IFace2,Feature);
    }
    bool BoundaryFaceBelongsTo(IModelDoc2 Document,IFace2 Face,IFeature Feature)
    {
        return Face!=null && Array(Feature.GetFaces()).OfType<IFace2>()
            .Any(Owned=>BoundaryObjectMatches(Document,Face,Owned));
    }
    bool BoundarySelectionMatchesFeature(IModelDoc2 Document,ISelectionMgr Selection,IFeature Expected,int ExpectedID)
    {
        if(Expected==null || Expected.GetID()!=ExpectedID || !IsBoundaryFeature(Expected)) return false;
        try {
            string SelectedName,SelectedType;
            int SelectionType;
            double X,Y,Z;
            if(Selection.GetSelectionSpecification(1,out SelectedName,out SelectedType,out SelectionType,out X,out Y,out Z)
                && !String.IsNullOrEmpty(SelectedName) && !String.IsNullOrEmpty(SelectedType)
                && BoundaryFeatureMatchesSpecification(Selection,Expected,SelectedName,SelectedType,SelectionType)) return true;
        } catch(COMException) { }
        return BoundarySelectedFaceBelongsTo(Document,Selection,Expected);
    }
    IFeature ReselectBoundaryFeature(IModelDoc2 Document,ISelectionMgr Selection,string Name,string Type,IFeature Expected,int ExpectedID,bool ClearAfter=true)
    {
        return ReselectBoundaryFeature(Document,Selection,()=>Document.Extension.SelectByID2(Name,Type,0,0,0,false,0,null,0),Expected,ExpectedID,ClearAfter);
    }
    IFeature ReselectBoundaryFeature(IModelDoc2 Document,ISelectionMgr Selection,Func<bool> Select,IFeature Expected,int ExpectedID,bool ClearAfter=true)
    {
        bool PriorContourSelection=Selection.EnableContourSelection;
        IFeature Resolved=null;
        Document.ClearSelection2(true);
        try {
            if(PriorContourSelection) Selection.EnableContourSelection=false;
            if(Select() && Selection.GetSelectedObjectCount2(-1)==1)
                Resolved=ResolveReselectedBoundary(Document,Selection,Expected,ExpectedID);
            return Resolved;
        } finally {
            try {
                if(ClearAfter || Resolved==null) Document.ClearSelection2(true);
            } finally {
                if(Selection.EnableContourSelection!=PriorContourSelection)
                    Selection.EnableContourSelection=PriorContourSelection;
            }
        }
    }
    IFeature ResolveReselectedBoundary(IModelDoc2 Document,ISelectionMgr Selection,IFeature Expected,int ExpectedID,List<string> Attempts=null)
    {
        var Raw=Selection.GetSelectedObject6(1,-1);
        var Direct=Raw as IFeature;
        if(Direct!=null) return Direct.GetID()==ExpectedID && IsBoundaryFeature(Direct)?Direct:null;
        var Selected=SelectedBoundaryFeature(Document,Selection,1,Attempts);
        if(Selected!=null && Selected.GetID()==ExpectedID && IsBoundaryFeature(Selected)) return Selected;
        if(Selected!=null && !(Raw is IFace2)) return null;
        if(BoundarySelectionMatchesFeature(Document,Selection,Expected,ExpectedID)) return Expected;
        return null;
    }
    IFeature ReselectBoundaryFeatureSilently(IModelDoc2 Document,ISelectionMgr Selection,IFeature Expected,int ExpectedID,string ExpectedType)
    {
        Selection.SuspendSelectionList();
        try {
            var Data=Selection.CreateSelectData();
            Data.Mark=0;
            if(!Selection.AddSelectionListObject(Expected,Data) || Selection.GetSelectedObjectCount2(-1)!=1
                || Selection.GetSelectedObjectMark(1)!=Data.Mark)
                return null;
            var Selected=ResolveReselectedBoundary(Document,Selection,Expected,ExpectedID);
            if(Selected!=null && Selected.GetID()==ExpectedID && Selected.GetTypeName2()==ExpectedType)
                return Selected;
            return null;
        } finally { Selection.ResumeSelectionList2(false); }
    }
    void RetainBoundaryInsertionHandles(IModelDoc2 Document,BoundaryFeatureObservation[] Candidates,int ID,string ExpectedType,List<string> Attempts,List<BoundaryFeatureObservation> Recovered)
    {
        foreach(var Candidate in Candidates.Where(Item=>Item.ID==ID && Item.Type==ExpectedType && Item.Reference!=null)) {
            try {
                var Feature=ResolveBoundaryPersistentReference(Document,Candidate.Reference) as IFeature;
                if(Feature==null || Feature.GetID()!=ID || Feature.GetTypeName2()!=ExpectedType) continue;
                var Observation=ObserveBoundaryFeature(Document,Feature,Attempts,true);
                if(Observation!=null && Observation.ID==ID && Observation.Type==ExpectedType) Recovered.Add(Observation);
                Attempts.Add("Observed insertion reference retains the native boundary identity");
                return;
            } catch(COMException Error) { Attempts.Add("Observed insertion reference: "+Error.Message); }
            catch(InvalidComObjectException Error) { Attempts.Add("Observed insertion reference: "+Error.Message); }
        }
        var Part=NativeCast<IPartDoc>(Document);
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Lookups=Candidates.Where(Item=>Item.ID==ID && Item.Type==ExpectedType).Select(Item=>Item.Handle).Distinct()
            .Select(Handle=>new KeyValuePair<string,Func<object>>("Observed insertion handle",()=>Handle))
            .Concat(BoundaryFeatureLookups(Part,ID,Candidates.Select(Item=>Item.Name))).ToList();
        foreach(var Candidate in Candidates.Where(Item=>!String.IsNullOrEmpty(Item.Name))
            .GroupBy(Item=>new { Item.Name, Item.Handle }).Select(Group=>Group.First()))
            Lookups.Add(new KeyValuePair<string,Func<object>>("BODYFEATURE insertion reference",()=>
                ReselectBoundaryFeature(Document,Selection,Candidate.Name,"BODYFEATURE",Candidate.Handle,ID,ClearAfter:false)));
        foreach(var Lookup in Lookups) {
            try {
                var Feature=Lookup.Value() as IFeature;
                var Observation=ObserveBoundaryFeature(Document,Feature,Attempts,true);
                if(Observation==null || Observation.ID!=ID || Observation.Type!=ExpectedType) {
                    Attempts.Add(Lookup.Key+": no matching pre-rebuild boundary identity");
                    continue;
                }
                Recovered.Add(Observation);
                var Resolved=ResolveBoundaryPersistentReference(Document,Observation.Reference) as IFeature;
                if(Resolved!=null && Resolved.GetID()==ID && Resolved.GetTypeName2()==ExpectedType) {
                    if(!ReferenceEquals(Resolved,Feature)) {
                        var ResolvedObservation=ObserveBoundaryFeature(Document,Resolved,Attempts,true);
                        if(ResolvedObservation!=null && ResolvedObservation.ID==ID && ResolvedObservation.Type==ExpectedType)
                            Recovered.Add(ResolvedObservation);
                    }
                    Attempts.Add(Lookup.Key+": retained pre-rebuild boundary identity and verified persistent reference");
                    return;
                }
                Attempts.Add(Lookup.Key+": retained pre-rebuild boundary identity without verified persistent reference");
            } catch(COMException Error) {
                Attempts.Add(Lookup.Key+" pre-rebuild identity: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            } catch(InvalidComObjectException Error) {
                Attempts.Add(Lookup.Key+" pre-rebuild identity: "+Error.Message);
            }
        }
    }
    BoundaryFeatureObservation NameInsertedBoundary(IModelDoc2 Document,BoundaryFeatureObservation[] Candidates,string ExpectedType,string Name,KeyValuePair<int,IFeature>[] RequestedProfiles,bool IdentityEstablished,List<string> Attempts,List<BoundaryFeatureObservation> Recovered,bool CaptureReferences=true,bool ImmediateOnly=false)
    {
        var Identities=Candidates.Select(Item=>Item.ID).Distinct().ToArray();
        if(Identities.Length!=1 || Candidates.Any(Item=>Item.Type!=ExpectedType)) return null;
        int ID=Identities[0];
        var Part=NativeCast<IPartDoc>(Document);
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Lookups=Candidates.Where(Item=>!String.IsNullOrEmpty(Item.Name))
            .GroupBy(Item=>Item.Name).Select(Group=>Group.First())
            .Select(Candidate=>new KeyValuePair<string,Func<object>>("BODYFEATURE insertion reselection",()=>
                ReselectBoundaryFeature(Document,Selection,Candidate.Name,"BODYFEATURE",Candidate.Handle,ID,ClearAfter:false))).ToList();
        Lookups.AddRange(Candidates.Select(Item=>Item.Handle).Distinct()
            .Select(Handle=>new KeyValuePair<string,Func<object>>("Observed insertion handle",()=>Handle)));
        int ImmediateLookupCount=Lookups.Count;
        Lookups.AddRange(BoundaryFeatureLookups(Part,ID,Candidates.Select(Item=>Item.Name)));
        foreach(var Candidate in Candidates) {
            if(Candidate.Reference!=null)
                Lookups.Add(new KeyValuePair<string,Func<object>>("Persistent insertion reference",()=>ResolveBoundaryPersistentReference(Document,Candidate.Reference)));
        }
        foreach(var Candidate in Candidates.GroupBy(Item=>Item.Handle).Select(Group=>Group.First())) {
            Lookups.Add(new KeyValuePair<string,Func<object>>("Silent insertion reselection",()=>
                ReselectBoundaryFeatureSilently(Document,Selection,Candidate.Handle,ID,ExpectedType)));
            if(!String.IsNullOrEmpty(Candidate.SelectionName) && !String.IsNullOrEmpty(Candidate.SelectionType))
                Lookups.Add(new KeyValuePair<string,Func<object>>("Qualified insertion reselection",()=>
                    ReselectBoundaryFeature(Document,Selection,Candidate.SelectionName,Candidate.SelectionType,Candidate.Handle,ID,ClearAfter:false)));
            Lookups.Add(new KeyValuePair<string,Func<object>>("Observed insertion handle reselection",()=>
                ReselectBoundaryFeature(Document,Selection,()=>Candidate.Handle.Select2(false,0),Candidate.Handle,ID,ClearAfter:false)));
        }
        var RecoveryLookups=ImmediateOnly?Lookups.Take(ImmediateLookupCount):
            Lookups.Concat(BoundaryDependencyLookups(Document,RequestedProfiles,ID,ExpectedType,Attempts))
                .Concat(BoundaryLiveFeatureLookups(Document,ID,Attempts));
        foreach(var Lookup in RecoveryLookups) {
            try {
                var Feature=Lookup.Value() as IFeature;
                if(Feature==null || Feature.GetID()!=ID || Feature.GetTypeName2()!=ExpectedType) {
                    Attempts.Add(Lookup.Key+": no matching insertion identity");
                    continue;
                }
                if(!Candidates.Any(Item=>ReferenceEquals(Item.Handle,Feature) && (!CaptureReferences || Item.Reference!=null)) && !Recovered.Any(Item=>ReferenceEquals(Item.Handle,Feature) && (!CaptureReferences || Item.Reference!=null))) {
                    var Observation=ObserveBoundaryFeature(Document,Feature,Attempts,CaptureReferences);
                    if(Observation!=null && Observation.ID==ID && Observation.Type==ExpectedType) Recovered.Add(Observation);
                }
                if(!IdentityEstablished) {
                    bool Warning;
                    if(Feature.GetErrorCode2(out Warning)!=0 || Feature.IsSuppressed()) continue;
                    if(!BoundaryProfileDependenciesMatch(Document,Feature,RequestedProfiles,Attempts)) {
                        Attempts.Add(Lookup.Key+": insertion profile dependencies not established");
                        continue;
                    }
                }
                if(Feature.Name!=Name) Feature.Name=Name;
                if(Feature.Name==Name && Feature.GetID()==ID) {
                    var Named=ObserveBoundaryFeature(Document,Feature,Attempts,CaptureReferences);
                    if(Named!=null && Named.ID==ID && Named.Type==ExpectedType && Named.Name==Name) {
                        if(IdentityEstablished) Attempts.Add(Lookup.Key+": retained new boundary identity before rebuild; native state and profile dependencies will be validated after rebuild");
                        return Named;
                    }
                }
                Attempts.Add("Boundary insertion name was not retained: "+Name);
            } catch(COMException Error) {
                Attempts.Add(Lookup.Key+" insertion name: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
            } catch(InvalidComObjectException Error) {
                Attempts.Add(Lookup.Key+" insertion name: "+Error.Message);
            }
        }
        return null;
    }
    IFeature InsertBoundary(IModelDoc2 Document,short Type,IFeature[][] Directions,string FeatureName,string Context)
    {
        Check(Type>=0 && Type<=3,"Invalid boundary operation type: "+Type);
        Check(Directions.Length==2,"Boundary requires two direction sets");
        short PrimaryCount=checked((short)Directions[0].Length), SecondaryCount=checked((short)Directions[1].Length);
        string ExpectedType=Type==3?"NetBlendCut":"NetBlend";
        bool Solid=Type!=2;
        bool FeatureScope=Type==1 || Type==3;
        const bool AutoSelect=true;
        var Manager=Document.FeatureManager;
        var RequestedProfiles=Directions.SelectMany(Profiles=>Profiles)
            .Select(Profile=>new KeyValuePair<int,IFeature>(Profile.GetID(),Profile)).ToArray();
        var InventoryAttempts=new List<string>();
        bool BeforeComplete;
        var BeforeTopLevel=new List<BoundaryFeatureObservation>();
        bool BeforeTopLevelComplete=CollectTopLevelBoundaryInventory(Document,BeforeTopLevel,InventoryAttempts);
        var BeforeInventory=BoundaryFeatureSnapshot(Document,InventoryAttempts,out BeforeComplete,
            RequireInventory:!BeforeTopLevelComplete,Profiles:RequestedProfiles);
        var Before=new HashSet<int>(BeforeInventory.Select(Item=>Item.ID));
        BeforeComplete=BeforeComplete && BeforeTopLevel.All(Item=>Before.Contains(Item.ID));
        Before.UnionWith(BeforeTopLevel.Select(Item=>Item.ID));
        var PreviousBoundaries=BeforeInventory.Concat(BeforeTopLevel).Where(Item=>IsBoundaryType(Item.Type)).ToArray();
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        bool PriorContourSelection=Selection.EnableContourSelection;
        IFeature Returned;
        BoundaryFeatureObservation[] Added;
        try {
            var SetupBoundaries=SelectNetBlendProfiles(Document,Directions,!Solid,InventoryAttempts)
                .Where(Item=>Item!=null && IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)).ToArray();
            var Arguments=new object[]{Type,PrimaryCount,SecondaryCount,false,NetBlendTessellationFactor,Solid,Solid,FeatureScope,AutoSelect,false,
                NetBlendInactiveLength,NetBlendInactiveLength,false,NetBlendThinWallType,false,false,NetBlendInactiveLength,false,NetBlendInactiveLength,true};
            Context=ProgramCall("IFeatureManager.InsertNetBlend",Context,Arguments);
            var NotifiedNames=new List<string>();
            DPartDocEvents_Event Events=null;
            bool RecordingNotifications=false;
            DPartDocEvents_AddItemNotifyEventHandler OnAdded=(EntityType,Name)=> {
                if(RecordingNotifications && EntityType==(int)swNotifyEntityType_e.swNotifyFeature && !String.IsNullOrEmpty(Name))
                    NotifiedNames.Add(Name);
                return 0;
            };
            try {
                Events=Document as DPartDocEvents_Event;
                if(Events!=null) Events.AddItemNotify+=OnAdded;
                else InventoryAttempts.Add("Boundary add-item notification interface unavailable");
            } catch(COMException Error) {
                InventoryAttempts.Add("Boundary add-item subscription: "+Error.Message);
                Events=null;
            } catch(InvalidComObjectException Error) {
                InventoryAttempts.Add("Boundary add-item subscription: "+Error.Message);
                Events=null;
            }
            var ImmediateEnumeration=new List<BoundaryFeatureObservation>();
            bool EnumeratedImmediately;
            bool ImmediateInventoryComplete=false;
            bool TopLevelProvesInsertion=false;
            BoundaryFeatureObservation ReturnObservation;
            BoundaryFeatureObservation[] ImmediateLast=new BoundaryFeatureObservation[0];
            var SelectionState=new List<Dictionary<string,object>>();
            var ImmediateSelected=new List<BoundaryFeatureObservation>();
            var SelectionAttempts=new List<string>();
            var CapturedSelections=new Dictionary<int,Tuple<object,Tuple<string,string,int>>>();
            var ResolvedSelections=new HashSet<int>();
            var Recovered=new List<BoundaryFeatureObservation>();
            BoundaryFeatureObservation Named=null;
            BoundaryFeatureObservation EarlyLast=null;
            try {
                var PreviousLast=BoundaryLastFeature(Document,InventoryAttempts,false).SingleOrDefault();
                RecordingNotifications=true;
                Returned=Manager.InsertNetBlend(Type,PrimaryCount,SecondaryCount,false,NetBlendTessellationFactor,Solid,Solid,FeatureScope,AutoSelect,false,
                    NetBlendInactiveLength,NetBlendInactiveLength,false,NetBlendThinWallType,false,false,NetBlendInactiveLength,false,NetBlendInactiveLength,true);
                RecordingNotifications=false;
                ReturnObservation=ObserveBoundaryFeature(Document,Returned,InventoryAttempts,false);
                int SelectedCount=0;
                try { if(ReturnObservation==null) SelectedCount=Selection.GetSelectedObjectCount2(-1); }
                catch(COMException Error) { SelectionAttempts.Add("Selection count: "+Error.Message); }
                catch(InvalidComObjectException Error) { SelectionAttempts.Add("Selection count: "+Error.Message); }
                for(int Index=1;Index<=SelectedCount;Index++) {
                    object Selected=null;
                    var Metadata=Row("slot",Index);
                    try {
                        Metadata["mark"]=Selection.GetSelectedObjectMark(Index);
                        Metadata["type"]=Selection.GetSelectedObjectType3(Index,-1);
                    } catch(COMException Error) { SelectionAttempts.Add("Selection "+Index+" metadata: "+Error.Message); }
                    catch(InvalidComObjectException Error) { SelectionAttempts.Add("Selection "+Index+" metadata: "+Error.Message); }
                    var Specification=NetBlendSelectionSpecification(Selection,Index);
                    try { Selected=Selection.GetSelectedObject6(Index,-1); }
                    catch(COMException Error) { SelectionAttempts.Add("Selection "+Index+" object: "+Error.Message); }
                    catch(InvalidComObjectException Error) { SelectionAttempts.Add("Selection "+Index+" object: "+Error.Message); }
                    Metadata["specification"]=Specification==null?null:Row("name",Specification.Item1,"type",Specification.Item2,"selection_type",Specification.Item3);
                    SelectionState.Add(Metadata);
                    CapturedSelections[Index]=Tuple.Create(Selected,Specification);
                }
                foreach(var Captured in CapturedSelections) {
                    int Index=Captured.Key;
                    object Selected=Captured.Value.Item1;
                    try {
                        var Handle=Selected as IFeature;
                        var Face=Selected as IFace2;
                        if(Handle==null && Face!=null) Handle=Face.GetFeature() as IFeature;
                        var SelectedIdentity=ObserveBoundaryFeature(Document,Handle,SelectionAttempts,false);
                        if(SelectedIdentity!=null && IsBoundaryType(SelectedIdentity.Type) && !Before.Contains(SelectedIdentity.ID)) {
                            ImmediateSelected.Add(SelectedIdentity);
                            ResolvedSelections.Add(Index);
                        }
                    } catch(COMException Error) { SelectionAttempts.Add("Immediate selection "+Index+" identity: "+Error.Message); }
                    catch(InvalidComObjectException Error) { SelectionAttempts.Add("Immediate selection "+Index+" identity: "+Error.Message); }
                }
                if(ReturnObservation==null)
                    ImmediateLast=BoundaryLastFeature(Document,InventoryAttempts,false).Where(Item=>!Before.Contains(Item.ID)).ToArray();
                RetainBoundarySelectionSpecifications(Selection,CapturedSelections,ImmediateLast,ImmediateSelected,ResolvedSelections,SelectionAttempts);
                if(ReturnObservation==null && PreviousLast!=null && ImmediateLast.Length==1) {
                    var Last=ImmediateLast[0];
                    bool UnmarkedSelection=SelectedCount==1 && SelectionState.Count==1
                        && SelectionState[0].ContainsKey("mark") && (int)SelectionState[0]["mark"]==0;
                    if(UnmarkedSelection && Last.Type==ExpectedType && ImmediateSelected.Count==0) {
                        try {
                            var Face=CapturedSelections[1].Item1 as IFace2;
                            if(BoundaryFaceBelongsTo(Document,Face,Last.Handle)) {
                                ImmediateSelected.Add(Last);
                                SelectionAttempts.Add("Immediate unmarked selection belongs to last-added boundary: "+Last.ID);
                            }
                        } catch(COMException Error) { SelectionAttempts.Add("Immediate last-added face ownership: "+Error.Message); }
                        catch(InvalidComObjectException Error) { SelectionAttempts.Add("Immediate last-added face ownership: "+Error.Message); }
                    }
                    bool SelectedInsertion=UnmarkedSelection && ImmediateSelected.Count==1
                        && ImmediateSelected[0].ID==Last.ID && ImmediateSelected[0].Type==Last.Type;
                    if(Last.ID!=PreviousLast.ID && Last.Type==ExpectedType && !Before.Contains(Last.ID)
                        && SetupBoundaries.Length==0
                        && ImmediateSelected.All(Item=>Item.ID==Last.ID && Item.Type==Last.Type)
                        && (BeforeComplete || NotifiedNames.Contains(Last.Name) || SelectedInsertion)) {
                        InventoryAttempts.Add("Null insertion return: last-added feature changed during insertion from "+PreviousLast.ID+" to "+Last.ID);
                        EarlyLast=Last;
                        Named=NameInsertedBoundary(Document,ImmediateSelected.Concat(new[]{Last}).ToArray(),ExpectedType,FeatureName,RequestedProfiles,true,
                            InventoryAttempts,Recovered,CaptureReferences:false,ImmediateOnly:true);
                    }
                }
                EnumeratedImmediately=CollectBoundaryFeatureObservations(Document,ImmediateEnumeration,InventoryAttempts,"Immediate GetFeatures",()=>
                    Array(Manager.GetFeatures(false)).Select(Item=>Item as IFeature),false);
                var NewBoundaries=ImmediateEnumeration.Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)).ToArray();
                if(BeforeComplete && EnumeratedImmediately) {
                    try {
                        ImmediateInventoryComplete=CompleteBoundaryInventory(ImmediateEnumeration,null,Manager.GetFeatureCount(false))
                            && RetainsExistingBoundaries(PreviousBoundaries,ImmediateEnumeration);
                    } catch(COMException Error) { InventoryAttempts.Add("Immediate inventory count: "+Error.Message); }
                    catch(InvalidComObjectException Error) { InventoryAttempts.Add("Immediate inventory count: "+Error.Message); }
                }
                if(ReturnObservation==null && !ImmediateInventoryComplete && BeforeTopLevelComplete) {
                    var AfterTopLevel=new List<BoundaryFeatureObservation>();
                    bool AfterTopLevelComplete=CollectTopLevelBoundaryInventory(Document,AfterTopLevel,InventoryAttempts);
                    var TopLevelAdded=AfterTopLevel.Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID))
                        .GroupBy(Item=>new { Item.ID,Item.Type }).Select(Group=>Group.Last()).ToArray();
                    if(AfterTopLevelComplete && TopLevelAdded.Length==1 && TopLevelAdded[0].Type==ExpectedType
                        && BeforeTopLevel.Where(Item=>IsBoundaryType(Item.Type)).All(Item=>AfterTopLevel.Any(Current=>Current.ID==Item.ID && Current.Type==Item.Type))) {
                        var Candidate=TopLevelAdded[0];
                        TopLevelProvesInsertion=NewBoundaries.Concat(SetupBoundaries).Concat(ImmediateSelected).Concat(ImmediateLast.Where(Item=>IsBoundaryType(Item.Type)))
                            .All(Item=>Item.ID==Candidate.ID && Item.Type==Candidate.Type);
                        if(TopLevelProvesInsertion)
                            InventoryAttempts.Add("Null insertion return: count-confirmed before and after top-level boundary delta without conflicting observed boundary identities");
                    }
                    ImmediateEnumeration.AddRange(AfterTopLevel);
                    NewBoundaries=ImmediateEnumeration.Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)).ToArray();
                }
                if(Named==null)
                    RetainBoundarySelectionSpecifications(Selection,CapturedSelections,NewBoundaries,ImmediateSelected,ResolvedSelections,SelectionAttempts);
                bool InventoryProvesInsertion=ReturnObservation==null && (ImmediateInventoryComplete || TopLevelProvesInsertion) && NewBoundaries.Select(Item=>Item.ID).Distinct().Count()==1
                    && NewBoundaries.All(Item=>Item.Type==ExpectedType)
                    && SetupBoundaries.Concat(ImmediateSelected).Concat(ImmediateLast.Where(Item=>IsBoundaryType(Item.Type)))
                        .All(Item=>NewBoundaries.Any(Candidate=>Candidate.ID==Item.ID && Candidate.Type==Item.Type));
                TopLevelProvesInsertion=TopLevelProvesInsertion && InventoryProvesInsertion;
                if(InventoryProvesInsertion && Named==null)
                    Named=NameInsertedBoundary(Document,NewBoundaries.Concat(ImmediateSelected).Concat(ImmediateLast.Where(Item=>IsBoundaryType(Item.Type))).ToArray(),
                        ExpectedType,FeatureName,RequestedProfiles,true,InventoryAttempts,Recovered,CaptureReferences:false,ImmediateOnly:true);
                if(ReturnObservation==null && !InventoryProvesInsertion && Named==null) {
                    var InsertionInventory=ImmediateLast.Concat(NewBoundaries).ToArray();
                    var SelectedNames=CapturedSelections.Where(Item=>SelectionState[Item.Key-1].ContainsKey("mark")
                        && (int)SelectionState[Item.Key-1]["mark"]==0).Select(Item=>Item.Value.Item2)
                        .Where(Item=>Item!=null && Item.Item3==(int)swSelectType_e.swSelBODYFEATURES && Item.Item2=="BODYFEATURE")
                        .Select(Item=>Item.Item1);
                    var InsertionNames=SelectedNames.Concat(NotifiedNames).Concat(InsertionInventory.Where(Item=>Item.Type==ExpectedType).Select(Item=>Item.Name))
                        .Where(Name=>!String.IsNullOrEmpty(Name)).Distinct().ToArray();
                    foreach(var Name in InsertionNames) {
                        var Selected=SelectInsertedBoundaryByName(Document,Name,ExpectedType,Before,SelectionAttempts,InsertionInventory);
                        if(Selected!=null) ImmediateSelected.Add(Selected);
                    }
                }
                if(ReturnObservation==null && !InventoryProvesInsertion && ImmediateLast.Length==0)
                    ImmediateLast=BoundaryLastFeature(Document,InventoryAttempts,false).Where(Item=>!Before.Contains(Item.ID)).ToArray();
                if(InventoryProvesInsertion)
                    InventoryAttempts.Add("Null insertion return: count-confirmed new boundary identity in immediate feature inventory before selection recovery");
                if(!InventoryProvesInsertion) {
                    for(int Index=0;Index<ImmediateSelected.Count;Index++)
                        ImmediateSelected[Index]=RefreshBoundaryReference(Document,ImmediateSelected[Index],SelectionAttempts);
                    foreach(var Candidate in NewBoundaries) {
                        var Referenced=RefreshBoundaryReference(Document,Candidate,InventoryAttempts);
                        if(!ReferenceEquals(Referenced,Candidate))
                            ImmediateEnumeration.Add(Referenced);
                    }
                }
                if(ReturnObservation!=null)
                    ReturnObservation=RefreshBoundaryReference(Document,ReturnObservation,InventoryAttempts);
                if(!TopLevelProvesInsertion)
                    ImmediateLast=ImmediateLast.Select(Item=>RefreshBoundaryReference(Document,Item,InventoryAttempts)).ToArray();
            } finally {
                RecordingNotifications=false;
                if(Events!=null) {
                    try { Events.AddItemNotify-=OnAdded; }
                    catch(COMException Error) { InventoryAttempts.Add("Boundary add-item unsubscribe: "+Error.Message); }
                    catch(InvalidComObjectException Error) { InventoryAttempts.Add("Boundary add-item unsubscribe: "+Error.Message); }
                }
            }
            var EnumeratedBoundaries=ImmediateEnumeration.Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)).ToArray();
            foreach(var Captured in CapturedSelections) {
                if(ResolvedSelections.Contains(Captured.Key)) continue;
                var Face=Captured.Value.Item1 as IFace2;
                if(Face==null) continue;
                foreach(var Candidate in ImmediateLast.Concat(EnumeratedBoundaries).Where(Item=>Item.Type==ExpectedType)
                    .GroupBy(Item=>Item.Handle).Select(Group=>Group.First())) {
                    try {
                        if(!BoundaryFaceBelongsTo(Document,Face,Candidate.Handle)) continue;
                        ImmediateSelected.Add(Candidate);
                        SelectionAttempts.Add("Immediate selection "+Captured.Key+" belongs to faces of observed boundary: "+Candidate.ID);
                    } catch(COMException Error) { SelectionAttempts.Add("Immediate selected face ownership: "+Error.Message); }
                    catch(InvalidComObjectException Error) { SelectionAttempts.Add("Immediate selected face ownership: "+Error.Message); }
                }
            }
            var NotifiedBoundaries=new BoundaryFeatureObservation[0];
            if(ReturnObservation==null) {
                var NamedObservations=ImmediateLast.Concat(EnumeratedBoundaries).Concat(ImmediateSelected)
                    .Concat(EarlyLast==null?new BoundaryFeatureObservation[0]:new[]{EarlyLast})
                    .Where(Item=>IsBoundaryType(Item.Type) && NotifiedNames.Contains(Item.Name)).ToArray();
                var UnresolvedNames=NotifiedNames.Except(NamedObservations.Select(Item=>Item.Name));
                if(ImmediateInventoryComplete) UnresolvedNames=Enumerable.Empty<string>();
                else if(TopLevelProvesInsertion) UnresolvedNames=UnresolvedNames.Except(ImmediateEnumeration.Select(Item=>Item.Name));
                NotifiedBoundaries=NamedObservations.Concat(BoundaryNotifiedFeatures(Document,UnresolvedNames,Before,InventoryAttempts)).ToArray();
            }
            bool ConsistentBoundaryDelta=EnumeratedBoundaries.Select(Item=>Item.ID).Distinct().Count()==1
                && EnumeratedBoundaries.All(Item=>Item.Type==ExpectedType)
                && (ReturnObservation==null || EnumeratedBoundaries.Any(Item=>Item.ID==ReturnObservation.ID && Item.Type==ReturnObservation.Type))
                && ImmediateLast.Where(Item=>IsBoundaryType(Item.Type)).All(Item=>EnumeratedBoundaries.Any(Candidate=>Candidate.ID==Item.ID && Candidate.Type==Item.Type))
                && SetupBoundaries.Concat(ImmediateSelected).Concat(NotifiedBoundaries).All(Item=>EnumeratedBoundaries.Any(Candidate=>Candidate.ID==Item.ID && Candidate.Type==Item.Type));
            bool ImmediateUniqueDelta=ImmediateInventoryComplete && ConsistentBoundaryDelta;
            bool CorroboratedIdentity=BeforeComplete && EnumeratedImmediately && ReturnObservation==null && ConsistentBoundaryDelta
                && RetainsExistingBoundaries(PreviousBoundaries,ImmediateEnumeration)
                && ImmediateLast.Concat(ImmediateSelected).Concat(NotifiedBoundaries).Any(Item=>Item.Type==ExpectedType);
            bool LastAddedProvesInsertion=EarlyLast!=null
                && EnumeratedBoundaries.Concat(ImmediateLast.Where(Item=>IsBoundaryType(Item.Type)))
                    .Concat(ImmediateSelected).Concat(SetupBoundaries).Concat(NotifiedBoundaries)
                    .All(Item=>Item.ID==EarlyLast.ID && Item.Type==EarlyLast.Type);
            if(LastAddedProvesInsertion)
                InventoryAttempts.Add("Null insertion return: retained changed last-added boundary identity without conflicting observed boundary identities");
            bool RecoverImmediateSelection=!ImmediateUniqueDelta && !CorroboratedIdentity && !TopLevelProvesInsertion && !LastAddedProvesInsertion;
            if(RecoverImmediateSelection) {
                if(ImmediateLast.Length==0)
                    ImmediateLast=BoundaryLastFeature(Document,InventoryAttempts,true).Where(Item=>!Before.Contains(Item.ID)).ToArray();
                else
                    ImmediateLast=ImmediateLast.Concat(ImmediateLast.Where(Item=>Item.Reference==null)
                        .Select(Item=>RefreshBoundaryReference(Document,Item,InventoryAttempts))).Distinct().ToArray();
                ReturnObservation=ReturnObservation==null
                    ?ObserveBoundaryFeature(Document,Returned,InventoryAttempts,true)
                    :RefreshBoundaryReference(Document,ReturnObservation,InventoryAttempts);
                foreach(var Candidate in EnumeratedBoundaries) {
                    var Referenced=RefreshBoundaryReference(Document,Candidate,InventoryAttempts);
                    if(!ReferenceEquals(Referenced,Candidate)) ImmediateEnumeration.Add(Referenced);
                }
                EnumeratedBoundaries=ImmediateEnumeration.Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)).ToArray();
            }
            var ImmediateSelectionInventory=ImmediateLast.Concat(ImmediateEnumeration).ToArray();
            if(ReturnObservation==null && RecoverImmediateSelection) {
                foreach(var Captured in CapturedSelections) {
                    if(ResolvedSelections.Contains(Captured.Key)) continue;
                    try {
                        var Handle=SelectedBoundaryFeature(Document,Selection,Captured.Key,SelectionAttempts,Captured.Value,ImmediateSelectionInventory);
                        var Selected=ObserveBoundaryFeature(Document,Handle,SelectionAttempts,true);
                        if(Selected==null || !IsBoundaryType(Selected.Type) || Before.Contains(Selected.ID)) continue;
                        ImmediateSelected.Add(Selected);
                        ResolvedSelections.Add(Captured.Key);
                    } catch(COMException Error) { SelectionAttempts.Add("Immediate selection "+Captured.Key+" owner: "+Error.Message); }
                    catch(InvalidComObjectException Error) { SelectionAttempts.Add("Immediate selection "+Captured.Key+" owner: "+Error.Message); }
                }
            }
            var ImmediateCandidates=ImmediateLast.Where(Item=>IsBoundaryType(Item.Type)).Concat(EnumeratedBoundaries)
                .Concat(ImmediateSelected).Concat(SetupBoundaries).Concat(NotifiedBoundaries)
                .Concat(EarlyLast==null?new BoundaryFeatureObservation[0]:new[]{EarlyLast}).ToArray();
            bool EstablishedInsertion=ImmediateUniqueDelta || CorroboratedIdentity || TopLevelProvesInsertion || LastAddedProvesInsertion;
            if(Named==null && ReturnObservation==null && EstablishedInsertion)
                Named=NameInsertedBoundary(Document,ImmediateCandidates,ExpectedType,FeatureName,RequestedProfiles,true,InventoryAttempts,Recovered);
            if(Selection.EnableContourSelection) Selection.EnableContourSelection=false;
            var ImmediateDependencies=new BoundaryFeatureObservation[0];
            if(ReturnObservation==null && ImmediateCandidates.Length==0) {
                ImmediateDependencies=BoundaryProfileDependencies(Document,RequestedProfiles.Select(Profile=>Profile.Value),InventoryAttempts,true)
                    .Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)).ToArray();
                ImmediateCandidates=ImmediateDependencies;
            }
            var ImmediateReverse=new List<BoundaryFeatureObservation>();
            if(ReturnObservation==null && ImmediateCandidates.Length==0) {
                CollectBoundaryFeatureObservations(Document,ImmediateReverse,InventoryAttempts,"Immediate reverse feature lookup",()=>
                    BoundaryReverseFeatureHandles(Document,InventoryAttempts,2),true);
                ImmediateCandidates=ImmediateReverse.Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)).ToArray();
            }
            if(ReturnObservation==null && !EstablishedInsertion && Named==null)
                Named=NameInsertedBoundary(Document,ImmediateCandidates,ExpectedType,FeatureName,RequestedProfiles,BeforeComplete,InventoryAttempts,Recovered);
            var ImmediateInventory=ImmediateSelectionInventory.Concat(ImmediateCandidates).Concat(Recovered)
                .Concat(ReturnObservation==null?new BoundaryFeatureObservation[0]:new[]{ReturnObservation})
                .Concat(Named==null?new BoundaryFeatureObservation[0]:new[]{Named}).Distinct().ToArray();
            bool AfterComplete=ImmediateUniqueDelta;
            var After=EstablishedInsertion?ImmediateInventory:
                BoundaryFeatureSnapshot(Document,InventoryAttempts,out AfterComplete,RequireInventory:false,CaptureReferences:true,Profiles:RequestedProfiles,Immediate:ImmediateInventory);
            Added=After.Where(Item=>!Before.Contains(Item.ID)).ToArray();
            bool CompleteDelta=BeforeComplete && AfterComplete;
            var Boundaries=Added.Where(Item=>IsBoundaryType(Item.Type)).ToArray();
            bool UniqueDelta=CompleteDelta && Boundaries.Select(Item=>Item.ID).Distinct().Count()==1
                && Boundaries.All(Item=>Item.Type==ExpectedType);
            bool RecoverFromSelection=ReturnObservation==null && !UniqueDelta && !EstablishedInsertion;
            if(RecoverFromSelection) {
                foreach(var Captured in CapturedSelections) {
                    int Index=Captured.Key;
                    if(ResolvedSelections.Contains(Index)) continue;
                    try {
                        var Handle=SelectedBoundaryFeature(Document,Selection,Index,SelectionAttempts,Captured.Value,After);
                        var Selected=ObserveBoundaryFeature(Document,Handle,SelectionAttempts,true);
                        if(Selected!=null && IsBoundaryType(Selected.Type) && !Before.Contains(Selected.ID)) {
                            ImmediateSelected.Add(Selected);
                        }
                    } catch(COMException Error) { SelectionAttempts.Add("Selection "+Index+" owner: "+Error.Message); }
                    catch(InvalidComObjectException Error) { SelectionAttempts.Add("Selection "+Index+" owner: "+Error.Message); }
                }
            }
            if(RecoverFromSelection) {
                foreach(var Captured in CapturedSelections) {
                    var Face=Captured.Value.Item1 as IFace2;
                    if(Face==null) continue;
                    foreach(var Candidate in Boundaries.Where(Item=>Item.Type==ExpectedType).GroupBy(Item=>Item.Handle).Select(Group=>Group.First())) {
                        try {
                            if(!BoundaryFaceBelongsTo(Document,Face,Candidate.Handle)) continue;
                            ImmediateSelected.Add(Candidate);
                            SelectionAttempts.Add("Selection "+Captured.Key+" belongs to faces of observed boundary: "+Candidate.ID);
                        } catch(COMException Error) { SelectionAttempts.Add("Selected face ownership: "+Error.Message); }
                        catch(InvalidComObjectException Error) { SelectionAttempts.Add("Selected face ownership: "+Error.Message); }
                    }
                }
            }
            var ObservedInsertionIDs=new HashSet<int>(Boundaries.Select(Item=>Item.ID));
            var SelectedBoundaries=new List<BoundaryFeatureObservation>();
            foreach(var Selected in ImmediateSelected) {
                if(ObservedInsertionIDs.Count==0 || (ObservedInsertionIDs.Contains(Selected.ID) && Selected.Type==ExpectedType))
                    SelectedBoundaries.Add(Selected);
                else
                    SelectionAttempts.Add("Immediate selection does not corroborate observed insertion identity: "+Selected.ID);
            }
            int? ReturnedID=ReturnObservation==null?(int?)null:ReturnObservation.ID;
            var SelectedIDs=SelectedBoundaries.Select(Item=>Item.ID).Distinct().ToArray();
            string State=Context+"; expected_type="+ExpectedType+"; returned_id="+(ReturnedID.HasValue?ReturnedID.Value.ToString():Returned==null?"null":"unreadable")
                +"; complete_inventory_delta="+CompleteDelta
                +"; immediate_unique_inventory_delta="+ImmediateUniqueDelta
                +"; immediate_corroborated_identity="+CorroboratedIdentity
                +"; top_level_inventory_delta="+TopLevelProvesInsertion
                +"; last_added_insertion_identity="+LastAddedProvesInsertion
                +"; unique_inventory_delta="+UniqueDelta
                +"; selection_recovery="+RecoverFromSelection
                +"; selections="+Json.Serialize(SelectionState)
                +"; selection_attempts="+Json.Serialize(SelectionAttempts)
                +"; inventory_attempts="+Json.Serialize(InventoryAttempts)
                +"; immediate_selected_features="+Json.Serialize(BoundaryFeatureInventory(ImmediateSelected.ToArray()))
                +"; selected_ids="+Json.Serialize(SelectedIDs)
                +"; immediate_last_added="+Json.Serialize(BoundaryFeatureInventory(ImmediateLast))
                +"; immediate_enumerated_boundaries="+Json.Serialize(BoundaryFeatureInventory(EnumeratedBoundaries))
                +"; immediate_reverse_features="+Json.Serialize(BoundaryFeatureInventory(ImmediateReverse.ToArray()))
                +"; immediate_profile_dependencies="+Json.Serialize(BoundaryFeatureInventory(ImmediateDependencies))
                +"; notified_feature_names="+Json.Serialize(NotifiedNames.ToArray())
                +"; notified_boundary_features="+Json.Serialize(BoundaryFeatureInventory(NotifiedBoundaries))
                +"; setup_features="+Json.Serialize(BoundaryFeatureInventory(SetupBoundaries))
                +"; added_features="+Json.Serialize(BoundaryFeatureInventory(Added));
            Check(!ReturnedID.HasValue || (ReturnObservation.Type==ExpectedType && !Before.Contains(ReturnedID.Value)),
                "Boundary insertion returned a different feature: "+State);
            var Inserted=(ReturnObservation==null?new BoundaryFeatureObservation[0]:new[]{ReturnObservation})
                .Concat(SelectedBoundaries).Concat(Boundaries).Concat(ImmediateCandidates)
                .Concat(Recovered).Concat(Named==null?new BoundaryFeatureObservation[0]:new[]{Named}).Distinct().ToArray();
            var InsertedIDs=Inserted.Select(Item=>Item.ID).Distinct().ToArray();
            Check(InsertedIDs.Length<=1 && Inserted.All(Item=>Item.Type==ExpectedType),
                "Boundary insertion observed conflicting new feature identities: "+State);
            int? InsertedID=InsertedIDs.Length==1?(int?)InsertedIDs[0]:null;
            var Candidates=Inserted;
            if(!ReturnedID.HasValue && Named==null && !EstablishedInsertion)
                Named=NameInsertedBoundary(Document,Candidates,ExpectedType,FeatureName,RequestedProfiles,BeforeComplete,InventoryAttempts,Recovered);
            if(!ReturnedID.HasValue && Named==null && InsertedID.HasValue)
                RetainBoundaryInsertionHandles(Document,Candidates,InsertedID.Value,ExpectedType,InventoryAttempts,Recovered);
            Candidates=Candidates.Concat(Recovered).Distinct().ToArray();
            int? NamedID=Named==null?(int?)null:Named.ID;
            State+="; named_insertion_id="+(NamedID.HasValue?NamedID.Value.ToString():(ReturnedID.HasValue || EstablishedInsertion || UniqueDelta)?"deferred until rebuild":"unresolved")
                +"; recovered_insertion_features="+Json.Serialize(BoundaryFeatureInventory(Recovered.ToArray()))
                +"; insertion_name_attempts="+Json.Serialize(InventoryAttempts);
            if(NamedID.HasValue) Candidates=new[]{Named}.Concat(Candidates.Where(Item=>Item.ID==NamedID.Value && Item.Type==ExpectedType)).ToArray();
            var Observed=Candidates.GroupBy(Item=>Item.Handle).SelectMany(Group=> {
                var References=Group.Select(Item=>Item.Reference).Where(Value=>Value!=null)
                    .GroupBy(Value=>Convert.ToBase64String(Value)).Select(Values=>Values.First()).ToArray();
                if(References.Length==0) References=new[]{BoundaryPersistentReference(Document,Group.Key)};
                return Group.SelectMany(Item=>References.Select(Reference=>new { Item.ID, Item.Name, Reference })).Distinct();
            }).ToArray();
            var RecoveryIDs=Candidates.Select(Item=>Item.ID).Distinct().ToArray();
            int? RecoveryID=RecoveryIDs.Length==1 && Candidates.All(Item=>Item.Type==ExpectedType)?(int?)RecoveryIDs[0]:null;
            State+="; recovery_id="+(RecoveryID.HasValue?RecoveryID.Value.ToString():"unresolved");
            Document.ClearSelection2(true);
            Rebuild(Document);
            var Part=NativeCast<IPartDoc>(Document);
            var RebuiltIdentities=new List<BoundaryFeatureObservation>();
            var RebuiltInventory=new List<BoundaryFeatureObservation>();
            bool RebuiltInventoryComplete=false;
            bool RebuiltTopLevelProvesInsertion=false;
            if(CollectBoundaryFeatureObservations(Document,RebuiltInventory,InventoryAttempts,"Rebuilt GetFeatures",()=>
                Array(Manager.GetFeatures(false)).Select(Item=>Item as IFeature))) {
                try {
                    RebuiltInventoryComplete=CompleteBoundaryInventory(RebuiltInventory,null,Manager.GetFeatureCount(false))
                        && RetainsExistingBoundaries(PreviousBoundaries,RebuiltInventory);
                } catch(COMException Error) { InventoryAttempts.Add("Rebuilt inventory count: "+Error.Message); }
                catch(InvalidComObjectException Error) { InventoryAttempts.Add("Rebuilt inventory count: "+Error.Message); }
            }
            if(BeforeTopLevelComplete && !RebuiltInventoryComplete) {
                var RebuiltTopLevel=new List<BoundaryFeatureObservation>();
                bool RebuiltTopLevelComplete=CollectTopLevelBoundaryInventory(Document,RebuiltTopLevel,InventoryAttempts);
                var RebuiltTopLevelAdded=RebuiltTopLevel.Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID)).ToArray();
                var RebuiltTopLevelIDs=RebuiltTopLevelAdded.Select(Item=>Item.ID).Distinct().ToArray();
                RebuiltTopLevelProvesInsertion=RebuiltTopLevelComplete && RebuiltTopLevelIDs.Length==1
                    && (!RecoveryID.HasValue || RecoveryID.Value==RebuiltTopLevelIDs[0])
                    && RebuiltTopLevelAdded.All(Item=>Item.Type==ExpectedType)
                    && BeforeTopLevel.Where(Item=>IsBoundaryType(Item.Type)).All(Item=>RebuiltTopLevel.Any(Current=>Current.ID==Item.ID && Current.Type==Item.Type))
                    && RebuiltInventory.Where(Item=>IsBoundaryType(Item.Type) && !Before.Contains(Item.ID))
                        .All(Item=>Item.ID==RebuiltTopLevelIDs[0] && Item.Type==ExpectedType);
                RebuiltInventory.AddRange(RebuiltTopLevel);
            }
            if(RecoveryID.HasValue) {
                RebuiltIdentities.AddRange(RebuiltInventory.Where(Item=>Item.ID==RecoveryID.Value && Item.Type==ExpectedType));
            }
            if(RecoveryID.HasValue && RebuiltIdentities.Count==0) {
                var RecoveryNames=Observed.Where(Item=>Item.ID==RecoveryID.Value).Select(Item=>Item.Name);
                if(NamedID==RecoveryID) RecoveryNames=new[]{FeatureName}.Concat(RecoveryNames);
                var RebuildLookups=Observed.Where(Item=>Item.ID==RecoveryID.Value && Item.Reference!=null)
                    .Select(Item=>Item.Reference).Distinct()
                    .Select(Reference=>new KeyValuePair<string,Func<object>>("Persistent rebuilt boundary reference",()=>ResolveBoundaryPersistentReference(Document,Reference)))
                    .Concat(BoundaryFeatureLookups(Part,RecoveryID.Value,RecoveryNames)).ToList();
                foreach(var Candidate in Candidates.Where(Item=>Item.ID==RecoveryID.Value && Item.Type==ExpectedType)
                    .GroupBy(Item=>new { Item.SelectionName, Item.SelectionType, Item.Name }).Select(Group=>Group.First())) {
                    if(!String.IsNullOrEmpty(Candidate.SelectionName) && !String.IsNullOrEmpty(Candidate.SelectionType))
                        RebuildLookups.Add(new KeyValuePair<string,Func<object>>("Qualified rebuilt boundary reselection",()=>
                            ReselectBoundaryFeature(Document,Selection,Candidate.SelectionName,Candidate.SelectionType,Candidate.Handle,RecoveryID.Value)));
                    if(!String.IsNullOrEmpty(Candidate.Name))
                        RebuildLookups.Add(new KeyValuePair<string,Func<object>>("BODYFEATURE rebuilt boundary reselection",()=>
                            ReselectBoundaryFeature(Document,Selection,Candidate.Name,"BODYFEATURE",Candidate.Handle,RecoveryID.Value)));
                }
                foreach(var Lookup in RebuildLookups.Concat(BoundaryDependencyLookups(Document,RequestedProfiles,RecoveryID.Value,ExpectedType,InventoryAttempts))
                    .Concat(BoundaryLiveFeatureLookups(Document,RecoveryID.Value,InventoryAttempts))) {
                    try {
                        var Feature=Lookup.Value() as IFeature;
                        var Observation=ObserveBoundaryFeature(Document,Feature,InventoryAttempts,false);
                        if(Observation==null || Observation.ID!=RecoveryID.Value || Observation.Type!=ExpectedType) {
                            InventoryAttempts.Add(Lookup.Key+": no matching rebuilt boundary identity");
                            continue;
                        }
                        RebuiltIdentities.Add(Observation);
                        break;
                    } catch(COMException Error) {
                        InventoryAttempts.Add(Lookup.Key+" rebuilt identity: "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
                    } catch(InvalidComObjectException Error) {
                        InventoryAttempts.Add(Lookup.Key+" rebuilt identity: "+Error.Message);
                    }
                }
            }
            if(RebuiltIdentities.Count==0 && NotifiedNames.Count!=0)
                RebuiltIdentities.AddRange(BoundaryNotifiedFeatures(Document,NotifiedNames,Before,InventoryAttempts));
            var RebuiltAdded=(RebuiltInventoryComplete || RebuiltTopLevelProvesInsertion?RebuiltInventory.ToArray():
                BoundaryFeatureSnapshot(Document,InventoryAttempts,out RebuiltInventoryComplete,RequireInventory:!RecoveryID.HasValue && RebuiltIdentities.Count==0,
                    Profiles:RequestedProfiles,Immediate:RebuiltIdentities.ToArray()).Concat(RebuiltInventory).ToArray())
                .Concat(RebuiltIdentities).Where(Item=>!Before.Contains(Item.ID)).Distinct().ToArray();
            var Rebuilt=RebuiltAdded.Where(Item=>IsBoundaryType(Item.Type)).ToArray();
            var RebuiltIDs=Rebuilt.Select(Item=>Item.ID).Distinct().ToArray();
            State+="; rebuilt_added_features="+Json.Serialize(BoundaryFeatureInventory(RebuiltAdded));
            State+="; rebuilt_inventory_complete="+RebuiltInventoryComplete;
            State+="; rebuilt_top_level_inventory_delta="+RebuiltTopLevelProvesInsertion;
            State+="; rebuilt_id_lookups="+Json.Serialize(BoundaryFeatureInventory(RebuiltIdentities.ToArray()));
            State+="; rebuilt_inventory_attempts="+Json.Serialize(InventoryAttempts);
            var LiveLookupAttempts=new List<string>();
            var Resolved=new List<BoundaryFeatureObservation>();
            foreach(var Group in Candidates.GroupBy(Item=>Item.ID)) {
                if(RebuiltIDs.Contains(Group.Key)) continue;
                var LiveNames=Group.Select(Item=>Item.Name);
                if(NamedID==Group.Key) LiveNames=new[]{FeatureName}.Concat(LiveNames);
                var LiveLookups=Group.Where(Item=>Item.Type==ExpectedType).Select(Item=>Item.Handle).Distinct()
                    .Select(Handle=>new KeyValuePair<string,Func<object>>("Observed insertion handle after rebuild",()=>Handle)).ToList();
                LiveLookups.AddRange(BoundaryFeatureLookups(Part,Group.Key,LiveNames));
                foreach(var Observation in Observed.Where(Item=>Item.ID==Group.Key && Item.Reference!=null))
                    LiveLookups.Add(new KeyValuePair<string,Func<object>>("Persistent insertion reference",()=>ResolveBoundaryPersistentReference(Document,Observation.Reference)));
                foreach(var Specification in Group.Where(Item=>Item.Type==ExpectedType && !String.IsNullOrEmpty(Item.SelectionName) && !String.IsNullOrEmpty(Item.SelectionType))
                    .Select(Item=>new { Item.SelectionName, Item.SelectionType, Item.Handle }).Distinct())
                    LiveLookups.Add(new KeyValuePair<string,Func<object>>("Qualified insertion reselection",()=>
                        ReselectBoundaryFeature(Document,Selection,Specification.SelectionName,Specification.SelectionType,Specification.Handle,Group.Key)));
                foreach(var Candidate in Group.Where(Item=>Item.Type==ExpectedType && !String.IsNullOrEmpty(Item.Name))
                    .Select(Item=>new { Item.Name, Item.Handle }).Distinct())
                    LiveLookups.Add(new KeyValuePair<string,Func<object>>("BODYFEATURE insertion reselection: "+Candidate.Name,()=>
                        ReselectBoundaryFeature(Document,Selection,Candidate.Name,"BODYFEATURE",Candidate.Handle,Group.Key)));
                int DirectLookupCount=LiveLookups.Count;
                foreach(var Candidate in Group.Where(Item=>Item.Type==ExpectedType))
                    LiveLookups.Add(new KeyValuePair<string,Func<object>>("Silent insertion reselection",()=>
                        ReselectBoundaryFeatureSilently(Document,Selection,Candidate.Handle,Group.Key,ExpectedType)));
                foreach(var Candidate in Group.Where(Item=>Item.Type==ExpectedType))
                    LiveLookups.Add(new KeyValuePair<string,Func<object>>("Observed insertion handle reselection",()=>
                        ReselectBoundaryFeature(Document,Selection,()=>Candidate.Handle.Select2(false,0),Candidate.Handle,Group.Key)));
                foreach(var Lookup in LiveLookups.Take(DirectLookupCount).Concat(BoundaryDependencyLookups(Document,RequestedProfiles,Group.Key,ExpectedType,LiveLookupAttempts))
                    .Concat(BoundaryLiveFeatureLookups(Document,Group.Key,LiveLookupAttempts))
                    .Concat(LiveLookups.Skip(DirectLookupCount))) {
                    try {
                        var Feature=Lookup.Value() as IFeature;
                        if(Feature==null || Feature.GetID()!=Group.Key) {
                            LiveLookupAttempts.Add(Lookup.Key+": no matching live feature identity for ID "+Group.Key);
                            continue;
                        }
                        var Observation=ObserveBoundaryFeature(Document,Feature,LiveLookupAttempts,false);
                        if(Observation!=null) {
                            if(Observation.Type!=ExpectedType) {
                                LiveLookupAttempts.Add(Lookup.Key+": rebuilt insertion feature type did not match");
                                continue;
                            }
                            bool Warning;
                            if(Feature.GetErrorCode2(out Warning)!=0 || Feature.IsSuppressed()) {
                                LiveLookupAttempts.Add(Lookup.Key+": rebuilt insertion feature has a native error or suppression");
                                continue;
                            }
                            if(!BoundaryProfileDependenciesMatch(Document,Feature,RequestedProfiles,LiveLookupAttempts)) {
                                LiveLookupAttempts.Add(Lookup.Key+": rebuilt insertion feature lacks requested native profile dependencies");
                                continue;
                            }
                            Resolved.Add(Observation);
                            break;
                        }
                    } catch(COMException Error) {
                        LiveLookupAttempts.Add(Lookup.Key+": "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
                    } catch(InvalidComObjectException Error) {
                        LiveLookupAttempts.Add(Lookup.Key+": "+Error.Message);
                    }
                }
            }
            State+="; resolved_insertion_features="+Json.Serialize(BoundaryFeatureInventory(Resolved.ToArray()))
                +"; live_lookup_attempts="+Json.Serialize(LiveLookupAttempts);
            Rebuilt=Rebuilt.Concat(Resolved).ToArray();
            RebuiltIDs=Rebuilt.Select(Item=>Item.ID).Distinct().ToArray();
            Check(RebuiltIDs.Length==1 && Rebuilt.All(Item=>Item.Type==ExpectedType),
                "Boundary insertion and rebuild require exactly one new boundary identity of the requested type: "+State);
            int ID=RebuiltIDs[0];
            Check(!RecoveryID.HasValue || RecoveryID.Value==ID,
                "Observed recovery and rebuilt feature identities differ: "+State);
            Check(!InsertedID.HasValue || InsertedID.Value==ID,
                "Observed insertion and rebuilt feature identities differ: "+State);
            Check(!ReturnedID.HasValue || ReturnedID.Value==ID,
                "Boundary insertion return and rebuilt feature identities differ: "+State);
            Check(!NamedID.HasValue || NamedID.Value==ID,
                "Boundary insertion name and rebuilt feature identities differ: "+State);
            var LookupAttempts=new List<string>();
            var ObservedNames=Rebuilt.Where(Item=>Item.ID==ID).Select(Item=>Item.Name)
                .Concat(Observed.Where(Item=>Item.ID==ID).Select(Item=>Item.Name))
                .Concat(NamedID==ID?new[]{FeatureName}:new string[0])
                .Where(Name=>!String.IsNullOrEmpty(Name)).Distinct().ToArray();
            var RebuiltHandles=Rebuilt.Where(Item=>Item.ID==ID).Select(Item=>Item.Handle).Distinct().ToArray();
            var Lookups=RebuiltHandles
                .Select(Handle=>new KeyValuePair<string,Func<object>>("Rebuilt inventory",()=>Handle)).ToList();
            if(ReturnObservation==null) {
                foreach(var Name in ObservedNames)
                    Lookups.Add(new KeyValuePair<string,Func<object>>("Rebuilt BODYFEATURE selection: "+Name,()=> {
                        var Selected=SelectInsertedBoundaryByName(Document,Name,ExpectedType,Before,LookupAttempts,Rebuilt);
                        return Selected!=null && Selected.ID==ID?Selected.Handle:null;
                    }));
            }
            foreach(var Handle in Candidates.Where(Item=>Item.ID==ID && Item.Type==ExpectedType).Select(Item=>Item.Handle).Distinct().Except(RebuiltHandles))
                Lookups.Add(new KeyValuePair<string,Func<object>>("Observed insertion handle after rebuild",()=>Handle));
            Lookups.AddRange(BoundaryFeatureLookups(Part,ID,ObservedNames));
            foreach(var Reference in Observed.Where(Item=>Item.ID==ID).Select(Item=>Item.Reference).Where(Value=>Value!=null))
                Lookups.Add(new KeyValuePair<string,Func<object>>("Persistent boundary reference",()=>ResolveBoundaryPersistentReference(Document,Reference)));
            foreach(var Candidate in Rebuilt.Where(Item=>Item.ID==ID).GroupBy(Item=>Item.Handle).Select(Group=>Group.First())) {
                Lookups.Add(new KeyValuePair<string,Func<object>>("Rebuilt persistent boundary reference",()=>
                    ResolveBoundaryPersistentReference(Document,BoundaryPersistentReference(Document,Candidate.Handle))));
                Lookups.Add(new KeyValuePair<string,Func<object>>("Rebuilt qualified boundary reselection",()=> {
                    string SelectionType;
                    string SelectionName=Candidate.Handle.GetNameForSelection(out SelectionType);
                    return String.IsNullOrEmpty(SelectionName) || String.IsNullOrEmpty(SelectionType)?null:
                        ReselectBoundaryFeature(Document,Selection,SelectionName,SelectionType,Candidate.Handle,ID);
                }));
            }
            var SelectionSpecifications=Rebuilt.Concat(Candidates)
                .Where(Item=>Item.ID==ID && Item.Type==ExpectedType && !String.IsNullOrEmpty(Item.SelectionName) && !String.IsNullOrEmpty(Item.SelectionType))
                .Select(Item=>new { Item.SelectionName, Item.SelectionType, Item.Handle }).Distinct();
            foreach(var Specification in SelectionSpecifications)
                Lookups.Add(new KeyValuePair<string,Func<object>>("Qualified boundary reselection: "+Specification.SelectionType+" "+Specification.SelectionName,()=>
                    ReselectBoundaryFeature(Document,Selection,Specification.SelectionName,Specification.SelectionType,Specification.Handle,ID)));
            foreach(var Candidate in Rebuilt.Concat(Candidates)
                .Where(Item=>Item.ID==ID && Item.Type==ExpectedType && !String.IsNullOrEmpty(Item.Name))
                .Select(Item=>new { Item.Name, Item.Handle }).Distinct()) {
                Lookups.Add(new KeyValuePair<string,Func<object>>("BODYFEATURE reselection: "+Candidate.Name,()=>
                    ReselectBoundaryFeature(Document,Selection,Candidate.Name,"BODYFEATURE",Candidate.Handle,ID)));
            }
            int DirectRebuiltLookupCount=Lookups.Count;
            foreach(var Candidate in Rebuilt.Concat(Candidates).Where(Item=>Item.ID==ID && Item.Type==ExpectedType)
                .GroupBy(Item=>Item.Handle).Select(Group=>Group.First())) {
                Lookups.Add(new KeyValuePair<string,Func<object>>("Silent boundary reselection",()=>
                    ReselectBoundaryFeatureSilently(Document,Selection,Candidate.Handle,ID,ExpectedType)));
                Lookups.Add(new KeyValuePair<string,Func<object>>("Observed boundary handle reselection",()=>
                    ReselectBoundaryFeature(Document,Selection,()=>Candidate.Handle.Select2(false,0),Candidate.Handle,ID)));
            }
            foreach(var Lookup in Lookups.Take(DirectRebuiltLookupCount).Concat(BoundaryDependencyLookups(Document,RequestedProfiles,ID,ExpectedType,LookupAttempts))
                .Concat(BoundaryLiveFeatureLookups(Document,ID,LookupAttempts))
                .Concat(Lookups.Skip(DirectRebuiltLookupCount))) {
                try {
                    var Feature=Lookup.Value() as IFeature;
                    if(Feature==null) {
                        LookupAttempts.Add(Lookup.Key+": null or non-feature return");
                        continue;
                    }
                    if(Feature.GetID()!=ID || Feature.GetTypeName2()!=ExpectedType) {
                        LookupAttempts.Add(Lookup.Key+": returned a different native feature identity");
                        continue;
                    }
                    bool Warning=false;
                    int ErrorCode=Feature.GetErrorCode2(out Warning);
                    if(ErrorCode!=0 || Feature.IsSuppressed()) {
                        LookupAttempts.Add(Lookup.Key+": boundary handle has a native error or suppression; error="+ErrorCode+"; warning="+(ErrorCode!=0 && Warning));
                        continue;
                    }
                    if(!BoundaryProfileDependenciesMatch(Document,Feature,RequestedProfiles,LookupAttempts)) {
                        LookupAttempts.Add(Lookup.Key+": missing requested native profile dependencies");
                        continue;
                    }
                    if(Feature.Name!=FeatureName) Feature.Name=FeatureName;
                    if(Feature.Name!=FeatureName || Feature.GetID()!=ID) {
                        LookupAttempts.Add(Lookup.Key+": rebuilt boundary name or identity was not retained");
                        continue;
                    }
                    return Feature;
                } catch(COMException Error) {
                    LookupAttempts.Add(Lookup.Key+": "+Error.Message+" (HRESULT="+Error.ErrorCode+")");
                } catch(InvalidComObjectException Error) {
                    LookupAttempts.Add(Lookup.Key+": "+Error.Message);
                }
            }
            throw new InvalidOperationException("Cannot resolve and validate rebuilt boundary by native feature ID; attempts="+Json.Serialize(LookupAttempts)+": "+State);
        } finally {
            if(Selection.EnableContourSelection!=PriorContourSelection)
                Selection.EnableContourSelection=PriorContourSelection;
        }
    }
    static bool IsBoundaryFeature(IFeature Feature)
    {
        return IsBoundaryType(Feature.GetTypeName2());
    }
    static bool IsBoundaryType(string Type)
    {
        return Type=="NetBlend" || Type=="NetBlendCut";
    }
    static int NetBlendMark(int Direction,int Curve,bool Surface)
    {
        return (Surface?0:8192*(Curve+1))+Direction+1;
    }
    static bool NetBlendProfileMarkMatches(int Actual,int Expected)
    {
        return Actual==Expected || (Expected>=8192 && Actual==(Expected|4096));
    }
    static bool AddNetBlendProfileSelection(ISelectionMgr Selection,object Source,SelectData Data,int Mark)
    {
        if(Source is ISketchContour) Selection.EnableContourSelection=true;
        bool Added=false;
        Selection.SuspendSelectionList();
        try {
            if(Selection.AddSelectionListObject(Source,Data)) {
                int Count=Selection.GetSelectedObjectCount2(-1);
                Added=Count>0 && Enumerable.Range(1,Count).All(Slot=>NetBlendProfileMarkMatches(Selection.GetSelectedObjectMark(Slot),Mark));
            }
            return Added;
        } finally { Selection.ResumeSelectionList2(Added); }
    }
    bool SelectNetBlendProfile(IModelDoc2 Document,ISelectionMgr Selection,IFeature Profile,bool Append,int Mark,List<string> Diagnostics,out Tuple<double[],double[]> PickPoint)
    {
        PickPoint=null;
        int Before=Selection.GetSelectedObjectCount2(-1);
        bool PriorContourSelection=Selection.EnableContourSelection;
        object Curve=null;
        var Attempts=new List<Func<bool>>();
        var Data=Selection.CreateSelectData(); Data.Mark=Mark;
        var Sketch=Profile.GetSpecificFeature2() as ISketch;
        double[] SketchPoint=null, ModelPoint=null;
        bool CompleteContour=false;
        if(Sketch!=null) {
            var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()
                .Where(Segment=>!Segment.ConstructionGeometry).ToArray();
            foreach(var Segment in Segments) {
                var Point=SketchSegmentPickPoint(Segment);
                if(Point==null) continue;
                SketchPoint=Point;
                ModelPoint=Sketch.Is3D()?Point:Transform(Point,Sketch.ModelToSketchTransform.IInverse());
                Check(ModelPoint.Length==3 && ModelPoint.All(CurveFinite),"Invalid boundary selection point");
                Data.X=ModelPoint[0]; Data.Y=ModelPoint[1]; Data.Z=ModelPoint[2];
                break;
            }
            Check(ModelPoint!=null,"Boundary sketch has no usable curve selection point: "+Profile.Name);
            if(Segments.Length==1) {
                Curve=Segments[0];
                var QualifiedName=BoundarySegmentSelectionName(Selection,Segments[0],Profile);
                if(QualifiedName!=null)
                    Attempts.Add(()=>ReselectBoundarySegment(Document,Selection,QualifiedName,SketchPoint,Append,Mark));
                Attempts.Add(()=>Segments[0].Select4(Append,Data));
            } else if(Segments.Length>1) {
                try {
                    var Contours=Array(Sketch.GetSketchContours()).Select(Item=>Item as ISketchContour).ToArray();
                    if(Contours.Length==1 && Contours[0]!=null
                        && BoundaryMembersMatch(Document,Contours[0].Sketch,Contours[0].GetSketchSegments(),Profile,Sketch,Segments)) {
                        CompleteContour=true;
                        Curve=Contours[0];
                        Attempts.Add(()=> {
                            Selection.EnableContourSelection=true;
                            return Contours[0].Select2(Append,Data);
                        });
                    }
                } catch(COMException Error) { Diagnostics.Add("Boundary contour membership: "+Error.Message); }
                catch(InvalidComObjectException Error) { Diagnostics.Add("Boundary contour membership: "+Error.Message); }
            }
        }
        if(Curve!=null) Attempts.Add(()=>AddNetBlendProfileSelection(Selection,Curve,Data,Mark));
        try {
            string SelectionType;
            string SelectionName=Profile.GetNameForSelection(out SelectionType);
            if(!String.IsNullOrEmpty(SelectionName) && !String.IsNullOrEmpty(SelectionType)) {
                var NamedPoint=SketchPoint??new double[3];
                Func<bool> SelectNamed=()=>Document.Extension.SelectByID2(SelectionName,SelectionType,NamedPoint[0],NamedPoint[1],NamedPoint[2],Append,Mark,null,0);
                if(CompleteContour) Attempts.Insert(0,SelectNamed);
                else Attempts.Add(SelectNamed);
            }
        } catch(COMException) { }
        Attempts.Add(()=>Profile.Select2(Append,Mark));
        Attempts.Add(()=>AddNetBlendProfileSelection(Selection,Profile,Data,Mark));
        foreach(var Attempt in Attempts) {
            bool Selected=false;
            try {
                if(Attempt()) {
                    int SelectedCount=Selection.GetSelectedObjectCount2(-1);
                    var Points=ModelPoint==null?null:Tuple.Create(ModelPoint,SketchPoint);
                    if(SelectedCount>Before) {
                        var Slots=Enumerable.Range(Before+1,SelectedCount-Before).ToArray();
                        Selected=NetBlendProfileSlotsMatch(Document,Selection,Profile,Mark,Slots,Points,Diagnostics);
                        if(Selected) PickPoint=Points;
                    }
                }
                if(Selected) return true;
            } catch(COMException) { }
            catch(InvalidComObjectException) { }
            int Count=Selection.GetSelectedObjectCount2(-1);
            while(Count>Before) {
                if(Selection.DeSelect2(Count,-1)!=1 || Selection.GetSelectedObjectCount2(-1)!=Count-1) return false;
                Count--;
            }
            if(Count!=Before) return false;
            if(Selection.EnableContourSelection!=PriorContourSelection)
                Selection.EnableContourSelection=PriorContourSelection;
        }
        return false;
    }
    static Tuple<string,string,int> NetBlendSelectionSpecification(ISelectionMgr Selection,int Slot)
    {
        try { return BoundarySelectedSpecification(Selection,Slot); }
        catch(COMException) { return null; }
        catch(InvalidComObjectException) { return null; }
    }
    static object BoundarySelectionHandle(ISelectionMgr Selection,int Slot)
    {
        try { return NormalizeBoundaryCurveSource(Selection.GetSelectedObject6(Slot,-1)); }
        catch(COMException) { return null; }
        catch(InvalidComObjectException) { return null; }
    }
    bool NetBlendSelectionMatches(IModelDoc2 Document,ISelectionMgr Selection,IFeature[] Profiles,int[] Marks,int[] Types,object[] Sources,Tuple<string,string,int>[] Specifications,bool RequireMarks=true)
    {
        if(Selection.GetSelectedObjectCount2(-1)!=Marks.Length) return false;
        for(int Index=0;Index<Marks.Length;Index++) {
            int Slot=Index+1;
            if(RequireMarks && Selection.GetSelectedObjectMark(Slot)!=Marks[Index]) return false;
            bool SameType=Selection.GetSelectedObjectType3(Slot,-1)==Types[Index];
            var Specification=NetBlendSelectionSpecification(Selection,Slot);
            if(SameType && Specification!=null && !String.IsNullOrEmpty(Specification.Item1) && !String.IsNullOrEmpty(Specification.Item2)
                && Specification.Equals(Specifications[Index])) continue;
            var Current=BoundarySelectionHandle(Selection,Slot);
            if(SameType && BoundaryObjectMatches(Document,Current,Sources[Index])) continue;
            var Profile=Profiles[Index];
            var Sketch=Profile.GetSpecificFeature2() as ISketch;
            if(Sketch==null) return false;
            if(BoundarySelectionSpecification(Document,Selection,new[]{Slot},new[]{Profile},new[]{Sketch})[0]) continue;
            if(!BoundaryProfileMatches(Document,Current,Profile,Sketch)) return false;
        }
        return true;
    }
    static double[] NetBlendExpectedPickPoint(ISelectionMgr Selection,int Slot,Tuple<double[],double[]> Points)
    {
        int Kind=Selection.GetSelectedObjectType3(Slot,-1);
        var Source=BoundarySelectionHandle(Selection,Slot);
        bool SketchGeometry=Source is ISketchSegment || Source is ISketchContour || Source is ISketchRegion || Source is ISketchPath
            || Kind==(int)swSelectType_e.swSelSKETCHSEGS || Kind==(int)swSelectType_e.swSelEXTSKETCHSEGS
            || Kind==(int)swSelectType_e.swSelSKETCHCONTOUR || Kind==(int)swSelectType_e.swSelSKETCHREGION;
        return SketchGeometry?Points.Item2:Points.Item1;
    }
    static double[] NetBlendPickPoint(ISelectionMgr Selection,int Slot)
    {
        try {
            var Point=Selection.GetSelectionPoint2(Slot,-1) as double[];
            return Point!=null && Point.Length==3 && Point.All(CurveFinite)?Point:null;
        } catch(COMException) { return null; }
        catch(InvalidComObjectException) { return null; }
    }
    bool RestoreNetBlendPickPoints(ISelectionMgr Selection,Tuple<double[],double[]>[] PickPoints,List<string> Attempts,string Context)
    {
        for(int Index=0;Index<PickPoints.Length;Index++) {
            var Pick=PickPoints[Index];
            if(Pick==null) continue;
            int Slot=Index+1;
            var Expected=NetBlendExpectedPickPoint(Selection,Slot,Pick);
            var Actual=NetBlendPickPoint(Selection,Slot);
            if(SketchCommandPointMatches(Actual,Expected)) continue;
            var Point=Pick.Item1;
            if(!Selection.SetSelectionPoint2(Slot,-1,Point[0],Point[1],Point[2])
                || !SketchCommandPointMatches(NetBlendPickPoint(Selection,Slot),Expected)) {
                Attempts.Add(Context+": cannot restore boundary profile pick point at slot "+Slot
                    +"; expected="+Json.Serialize(Expected)+"; observed="+Json.Serialize(NetBlendPickPoint(Selection,Slot)));
                return false;
            }
            Attempts.Add(Context+": restored boundary profile pick point at slot "+Slot+"; prior="+Json.Serialize(Actual)+"; expected="+Json.Serialize(Expected));
        }
        return true;
    }
    bool NetBlendProfileSlotsMatch(IModelDoc2 Document,ISelectionMgr Selection,IFeature Profile,int Mark,int[] Slots,Tuple<double[],double[]> Pick,List<string> Attempts,bool RequireMarks=true)
    {
        if(Slots.Length==0 || (RequireMarks && Slots.Any(Slot=>!NetBlendProfileMarkMatches(Selection.GetSelectedObjectMark(Slot),Mark)))) return false;
        var Sketch=Profile.GetSpecificFeature2() as ISketch;
        var Members=Slots.Select(Slot=>BoundarySelectionHandle(Selection,Slot)).ToArray();
        if(Sketch==null) {
            if(Members.Length!=1) return false;
            var Feature=Members[0] as IFeature;
            var Face=Members[0] as IFace2;
            if(!BoundaryObjectMatches(Document,Members[0],Profile)
                && !(Feature!=null && Feature.GetID()==Profile.GetID())
                && !(Face!=null && Array(Profile.GetFaces()).Any(Owned=>BoundaryObjectMatches(Document,Face,Owned)))) return false;
        } else {
            object Source=Members.Length==1?Members[0]:Members;
            object Resolved;
            if(!BoundarySelectionSpecification(Document,Selection,Slots,new[]{Profile},new[]{Sketch})[0]
                && !BoundarySourceMatches(Document,Source,new[]{Profile},new[]{Sketch},out Resolved)[0]) return false;
        }
        if(Pick==null || Slots.Any(Slot=>SketchCommandPointMatches(NetBlendPickPoint(Selection,Slot),NetBlendExpectedPickPoint(Selection,Slot,Pick)))) return true;
        var PickSlots=Slots;
        if(Slots.Length>1 && Sketch!=null) {
            var PickSegments=Array(Sketch.GetSketchSegments()).OfType<ISketchSegment>()
                .Where(Segment=>!Segment.ConstructionGeometry && SketchCommandPointMatches(SketchSegmentPickPoint(Segment),Pick.Item2)).ToArray();
            PickSlots=PickSegments.Length==1?Slots.Where((Slot,Index)=>BoundaryCurveMemberMatches(Document,Members[Index],PickSegments[0])).ToArray():new int[0];
        }
        if(PickSlots.Length==1) {
            int Slot=PickSlots[0];
            var Point=Pick.Item1;
            if(Selection.SetSelectionPoint2(Slot,-1,Point[0],Point[1],Point[2])
                && SketchCommandPointMatches(NetBlendPickPoint(Selection,Slot),NetBlendExpectedPickPoint(Selection,Slot,Pick))) return true;
        }
        Attempts.Add("Boundary group pick point differs: mark="+Mark+" slots="+Json.Serialize(Slots)
            +" expected="+Json.Serialize(Slots.Select(Slot=>NetBlendExpectedPickPoint(Selection,Slot,Pick)).ToArray())
            +" observed="+Json.Serialize(Slots.Select(Slot=>NetBlendPickPoint(Selection,Slot)).ToArray()));
        return false;
    }
    bool NetBlendGroupedProfilesMatch(IModelDoc2 Document,ISelectionMgr Selection,IFeature[][] Directions,int[] Marks,Tuple<double[],double[]>[] PickPoints,List<string> Attempts)
    {
        var Profiles=Directions.SelectMany(Items=>Items).ToArray();
        var Groups=Directions.SelectMany((Items,Direction)=>BoundaryDirectionSlots(Selection,Direction,Items.Length)).ToArray();
        int Count=Selection.GetSelectedObjectCount2(-1);
        if(Groups.Length!=Profiles.Length || !Groups.SelectMany(Group=>Group).OrderBy(Slot=>Slot).SequenceEqual(Enumerable.Range(1,Count))) return false;
        for(int Index=0;Index<Groups.Length;Index++)
            if(!NetBlendProfileSlotsMatch(Document,Selection,Profiles[Index],Marks[Index],Groups[Index],PickPoints[Index],Attempts)) return false;
        return true;
    }
    BoundaryFeatureObservation[] SelectNetBlendProfiles(IModelDoc2 Document,IFeature[][] Directions,bool Surface,List<string> Attempts)
    {
        Check(Directions.Length==2,"Boundary requires two direction sets");
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Profiles=Directions.SelectMany(Items=>Items).ToArray();
        var Marks=Directions.SelectMany((Items,Direction)=>Items.Select((Profile,Curve)=>NetBlendMark(Direction,Curve,Surface))).ToArray();
        int[] Types=null;
        object[] Sources=null;
        Tuple<string,string,int>[] Specifications=null;
        int[][] SelectedGroups=null;
        int[] SelectedMarks=null;
        var PickPoints=new Tuple<double[],double[]>[Profiles.Length];
        Action RetainGroups=()=> {
            SelectedGroups=Directions.SelectMany((Items,Direction)=>BoundaryDirectionSlots(Selection,Direction,Items.Length)).ToArray();
            SelectedMarks=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1)).Select(Slot=>Selection.GetSelectedObjectMark(Slot)).ToArray();
        };
        Action SelectProfiles=()=> {
            Document.ClearSelection2(true);
            Selection.EnableContourSelection=false;
            for(int Index=0;Index<Profiles.Length;Index++) {
                Check(SelectNetBlendProfile(Document,Selection,Profiles[Index],Index!=0,Marks[Index],Attempts,out PickPoints[Index]),
                    "Select boundary direction curve: profile="+Profiles[Index].Name+" mark="+Marks[Index]+" attempts="+Json.Serialize(Attempts));
            }
            bool Flat=Selection.GetSelectedObjectCount2(-1)==Marks.Length
                && Enumerable.Range(0,Marks.Length).All(Index=>Selection.GetSelectedObjectMark(Index+1)==Marks[Index]);
            if(Flat) {
                Types=Enumerable.Range(1,Marks.Length).Select(Index=>Selection.GetSelectedObjectType3(Index,-1)).ToArray();
                Sources=Enumerable.Range(1,Marks.Length).Select(Index=>BoundarySelectionHandle(Selection,Index)).ToArray();
                Specifications=Enumerable.Range(1,Marks.Length).Select(Index=>NetBlendSelectionSpecification(Selection,Index)).ToArray();
                Check(RestoreNetBlendPickPoints(Selection,PickPoints,Attempts,"Initial boundary selection"),
                    "Set boundary profile pick points; attempts="+Json.Serialize(Attempts));
            } else {
                Types=null; Sources=null; Specifications=null;
                Check(NetBlendGroupedProfilesMatch(Document,Selection,Directions,Marks,PickPoints,Attempts),
                    "Boundary direction selection differs; attempts="+Json.Serialize(Attempts));
            }
            RetainGroups();
        };
        Func<string,bool> EnsureProfiles=Context=> {
            try {
                if(Types!=null && NetBlendSelectionMatches(Document,Selection,Profiles,Marks,Types,Sources,Specifications)
                    && RestoreNetBlendPickPoints(Selection,PickPoints,Attempts,Context)) {
                    RetainGroups();
                    return true;
                }
                if(NetBlendGroupedProfilesMatch(Document,Selection,Directions,Marks,PickPoints,Attempts)) {
                    RetainGroups();
                    Attempts.Add(Context+": retained complete native boundary curve groups and pick points");
                    return true;
                }
                if(Types!=null && NetBlendSelectionMatches(Document,Selection,Profiles,Marks,Types,Sources,Specifications,RequireMarks:false)) {
                    for(int Index=0;Index<Marks.Length;Index++) {
                        int Slot=Index+1;
                        if(Selection.GetSelectedObjectMark(Slot)==Marks[Index]) continue;
                        if(!Selection.SetSelectedObjectMark(Slot,Marks[Index],(int)swSelectionMarkAction_e.swSelectionMarkSet)) break;
                    }
                    if(NetBlendSelectionMatches(Document,Selection,Profiles,Marks,Types,Sources,Specifications)
                        && RestoreNetBlendPickPoints(Selection,PickPoints,Attempts,Context)) {
                        RetainGroups();
                        Attempts.Add(Context+": restored boundary profile marks and pick points in place");
                        return true;
                    }
                }
                if(Selection.GetSelectedObjectCount2(-1)==SelectedMarks.Length && SelectedGroups.Length==Profiles.Length
                    && SelectedGroups.SelectMany(Group=>Group).OrderBy(Slot=>Slot).SequenceEqual(Enumerable.Range(1,SelectedMarks.Length))
                    && Enumerable.Range(0,Profiles.Length).All(Index=>NetBlendProfileSlotsMatch(Document,Selection,Profiles[Index],Marks[Index],SelectedGroups[Index],PickPoints[Index],Attempts,RequireMarks:false))) {
                    for(int Index=0;Index<SelectedMarks.Length;Index++) {
                        int Slot=Index+1;
                        if(Selection.GetSelectedObjectMark(Slot)==SelectedMarks[Index]) continue;
                        if(!Selection.SetSelectedObjectMark(Slot,SelectedMarks[Index],(int)swSelectionMarkAction_e.swSelectionMarkSet)) break;
                    }
                    if(NetBlendGroupedProfilesMatch(Document,Selection,Directions,Marks,PickPoints,Attempts)) {
                        RetainGroups();
                        Attempts.Add(Context+": restored native boundary group marks and pick points in place");
                        return true;
                    }
                }
            }
            catch(COMException Error) { Attempts.Add(Context+": cannot read boundary selection: "+Error.Message); }
            catch(InvalidComObjectException Error) { Attempts.Add(Context+": cannot read boundary selection: "+Error.Message); }
            Attempts.Add(Context+": restoring marked boundary profiles after setup changed the selection");
            SelectProfiles();
            return false;
        };
        SelectProfiles();
        var SetupFeatures=new List<BoundaryFeatureObservation>();
        bool SetupComplete=false;
        for(int Pass=0;Pass<2 && !SetupComplete;Pass++) {
            SetupComplete=true;
            for(short Direction=0;Direction<Directions.Length && SetupComplete;Direction++) {
                for(short Curve=0;Curve<Directions[Direction].Length;Curve++) {
                    short Tangency=(short)swTangencyType_e.swTangencyNone;
                    string Call=ProgramCall("IFeatureManager.SetNetBlendCurveData","boundary curve setup",Direction,Curve,Tangency,0d,1d,true);
                    Attempts.Add(Call);
                    var Feature=Document.FeatureManager.SetNetBlendCurveData(Direction,Curve,Tangency,0,1,true);
                    SetupFeatures.Add(ObserveBoundaryFeature(Document,Feature,Attempts,true));
                    if(!EnsureProfiles(Call)) {
                        SetupComplete=false;
                        break;
                    }
                }
                if(!SetupComplete) break;
                string DirectionCall=ProgramCall("IFeatureManager.SetNetBlendDirectionData","boundary direction setup",Direction,NetBlendGlobalInfluence,(short)0,false,false);
                Attempts.Add(DirectionCall);
                var DirectionFeature=Document.FeatureManager.SetNetBlendDirectionData(Direction,
                    (short)swBoundaryBossCurveInfluenceType_e.swBoundaryBossCurve_GlobalInfluence,0,false,false);
                SetupFeatures.Add(ObserveBoundaryFeature(Document,DirectionFeature,Attempts,true));
                SetupComplete=EnsureProfiles(DirectionCall);
            }
            if(!SetupComplete && Pass==0) {
                Check(!SetupFeatures.Any(Feature=>Feature!=null && IsBoundaryType(Feature.Type)),
                    "Boundary setup returned a boundary feature before profile reselection; cannot safely replay setup; attempts="+Json.Serialize(Attempts));
                Attempts.Add("Boundary profiles were reselected; restarting curve and direction setup for the restored selection");
            }
        }
        Check(SetupComplete,"Boundary setup could not retain the selected profiles through a complete control pass; attempts="+Json.Serialize(Attempts));
        return SetupFeatures.Where(Feature=>Feature!=null).ToArray();
    }
    bool BoundaryObjectMatches(IModelDoc2 Document,object Source,object Expected,IFeature ExpectedSketchOwner=null)
    {
        if(Source==null || Expected==null) return false;
        if(ReferenceEquals(Source,Expected)) return true;
        var SourceSegment=Source as ISketchSegment;
        var ExpectedSegment=Expected as ISketchSegment;
        if(SourceSegment!=null && ExpectedSegment!=null) {
            try {
                if(!BoundarySegmentIDMatches(SourceSegment,ExpectedSegment)) return false;
                var SourceSketch=SourceSegment.GetSketch();
                var ExpectedSketch=ExpectedSegment.GetSketch();
                if(BoundaryObjectMatches(Document,SourceSketch,ExpectedSketch)) return true;
                var SourceOwner=BoundarySketchOwner(Document,SourceSketch);
                var ExpectedOwner=ExpectedSketchOwner??BoundarySketchOwner(Document,ExpectedSketch);
                if(SourceOwner!=null && ExpectedOwner!=null) return SourceOwner.GetID()==ExpectedOwner.GetID();
                var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
                string SourceName=BoundarySegmentSelectionName(Selection,SourceSegment,SourceOwner);
                string ExpectedName=BoundarySegmentSelectionName(Selection,ExpectedSegment,ExpectedOwner);
                if(!String.IsNullOrEmpty(SourceName) && String.Equals(SourceName,ExpectedName,StringComparison.Ordinal))
                    return true;
            } catch(COMException) { }
        }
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
            var LeftSegment=Source as ISketchSegment;
            var RightSegment=Expected as ISketchSegment;
            if(LeftSegment!=null && RightSegment!=null) {
                if(!BoundarySegmentIDMatches(LeftSegment,RightSegment)) return false;
                var LeftSketch=LeftSegment.GetSketch();
                var RightSketch=RightSegment.GetSketch();
                var LeftOwner=BoundarySketchOwner(Document,LeftSketch);
                var RightOwner=ExpectedSketchOwner??BoundarySketchOwner(Document,RightSketch);
                if(LeftOwner!=null && RightOwner!=null) return LeftOwner.GetID()==RightOwner.GetID();
                if(LeftSketch!=null && RightSketch!=null && BoundaryObjectMatches(Document,LeftSketch,RightSketch)) return true;
                if(LeftSketch!=null && RightOwner!=null && BoundaryObjectMatches(Document,LeftSketch,RightOwner)) return true;
                if(RightSketch!=null && LeftOwner!=null && BoundaryObjectMatches(Document,RightSketch,LeftOwner)) return true;
                string LeftQualified=BoundarySegmentSelectionName(Selection,LeftSegment,LeftOwner);
                string RightQualified=BoundarySegmentSelectionName(Selection,RightSegment,RightOwner);
                if(!String.IsNullOrEmpty(LeftQualified) && String.Equals(LeftQualified,RightQualified,StringComparison.Ordinal)) return true;
                if(RightOwner!=null && BoundarySegmentNameMatches(Document,Selection,LeftQualified,RightSegment,RightOwner)) return true;
                return LeftOwner!=null && BoundarySegmentNameMatches(Document,Selection,RightQualified,LeftSegment,LeftOwner);
            }
            string LeftName,LeftType,RightName,RightType;
            int LeftKind,RightKind;
            if(!Selection.GetSelectByIdSpecification(Source,out LeftName,out LeftType,out LeftKind)) return false;
            var ExpectedFeature=Expected as IFeature;
            if(ExpectedFeature!=null && BoundarySketchSpecificationMatches(Document,LeftName,LeftType,LeftKind,ExpectedFeature)) return true;
            if(!Selection.GetSelectByIdSpecification(Expected,out RightName,out RightType,out RightKind)) return false;
            var SourceFeature=Source as IFeature;
            if(SourceFeature!=null && BoundarySketchSpecificationMatches(Document,RightName,RightType,RightKind,SourceFeature)) return true;
            if(String.IsNullOrEmpty(LeftName) || LeftName!=RightName) return false;
            if(BoundaryQualifiedSegment(LeftName,LeftKind) && BoundaryQualifiedSegment(RightName,RightKind)) return true;
            return LeftKind==(int)swSelectType_e.swSelSKETCHES && LeftKind==RightKind && LeftType==RightType;
        } catch(COMException) { return false; }
    }
    static bool BoundaryQualifiedSegment(string Name,int Kind)
    {
        return !String.IsNullOrEmpty(Name) && Name.IndexOf('@')>0 && Name[Name.Length-1]!='@'
            && (Kind==(int)swSelectType_e.swSelSKETCHSEGS || Kind==(int)swSelectType_e.swSelEXTSKETCHSEGS);
    }
    bool ReselectBoundarySegment(IModelDoc2 Document,ISelectionMgr Selection,string Name,double[] Point,bool Append,int Mark)
    {
        bool ActiveSketch=Document.SketchManager.ActiveSketch!=null;
        var Types=ActiveSketch?new[]{"SKETCHSEGMENT","EXTSKETCHSEGMENT"}:new[]{"EXTSKETCHSEGMENT","SKETCHSEGMENT"};
        int Before=Selection.GetSelectedObjectCount2(-1);
        foreach(string Type in Types) {
            if(Document.Extension.SelectByID2(Name,Type,Point[0],Point[1],Point[2],Append,Mark,null,0)) return true;
            if(Selection.GetSelectedObjectCount2(-1)!=Before) return false;
        }
        return false;
    }
    static string BoundarySegmentSelectionName(ISelectionMgr Selection,ISketchSegment Segment,IFeature Profile)
    {
        if(Segment==null) return null;
        try {
            string Name,Type;
            int Kind;
            if(Selection.GetSelectByIdSpecification(Segment,out Name,out Type,out Kind)
                && BoundaryQualifiedSegment(Name,Kind)) return Name;
        } catch(COMException) { }
        catch(InvalidComObjectException) { }
        try {
            var Sketch=Profile==null?Segment.GetSketch():null;
            Profile=Profile??Sketch as IFeature;
            string SketchName=null, Type;
            if(Profile!=null) SketchName=Profile.GetNameForSelection(out Type);
            else if(Sketch!=null) {
                int Kind;
                if(!Selection.GetSelectByIdSpecification(Sketch,out SketchName,out Type,out Kind)
                    || Kind!=(int)swSelectType_e.swSelSKETCHES) SketchName=null;
            }
            string SegmentName=Segment.GetName();
            if(!String.IsNullOrEmpty(SketchName) && !String.IsNullOrEmpty(SegmentName)) {
                if(SegmentName.IndexOf('@')<0) return SegmentName+"@"+SketchName;
                if(SegmentName.EndsWith("@"+SketchName,StringComparison.Ordinal)) return SegmentName;
            }
        } catch(COMException) { }
        catch(InvalidComObjectException) { }
        return null;
    }
    bool BoundarySegmentNameMatches(IModelDoc2 Document,ISelectionMgr Selection,string Name,ISketchSegment Segment,IFeature Profile)
    {
        if(String.IsNullOrEmpty(Name)) return false;
        int Separator=Name.IndexOf('@');
        if(Separator<=0 || Separator==Name.Length-1) return false;
        string NativeName=BoundarySegmentSelectionName(Selection,Segment,Profile);
        if(String.Equals(Name,NativeName,StringComparison.Ordinal)) return true;
        string SegmentName=Segment.GetName();
        if(String.IsNullOrEmpty(SegmentName)) return false;
        int SegmentSeparator=SegmentName.IndexOf('@');
        if(SegmentSeparator>=0) SegmentName=SegmentName.Substring(0,SegmentSeparator);
        if(!String.Equals(Name.Substring(0,Separator),SegmentName,StringComparison.Ordinal)) return false;
        string SketchType;
        Profile.GetNameForSelection(out SketchType);
        return BoundarySketchSpecificationMatches(Document,Name.Substring(Separator+1),SketchType,
            (int)swSelectType_e.swSelSKETCHES,Profile);
    }
    static byte[] BoundaryPersistentReference(IModelDoc2 Document,object Source)
    {
        if(Source==null) return null;
        try {
            var Reference=Document.Extension.GetPersistReference3(Source) as byte[];
            return Reference!=null && Reference.Length>0?Reference:null;
        } catch(COMException) { return null; }
        catch(InvalidComObjectException) { return null; }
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
    IFeature BoundarySketchOwner(IModelDoc2 Document,ISketch Sketch)
    {
        if(Sketch==null) return null;
        var Owner=Sketch as IFeature;
        if(Owner!=null) return Owner;
        string Name=null,Type=null;
        int Kind=0;
        bool HasSpecification=false;
        try {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            HasSpecification=Selection.GetSelectByIdSpecification(Sketch,out Name,out Type,out Kind)
                && Kind==(int)swSelectType_e.swSelSKETCHES && !String.IsNullOrEmpty(Name) && !String.IsNullOrEmpty(Type);
            if(HasSpecification) {
                var Named=NativeCast<IPartDoc>(Document).FeatureByName(Name) as IFeature;
                if(Named!=null && Named.GetSpecificFeature2() is ISketch
                    && BoundarySketchSpecificationMatches(Document,Name,Type,Kind,Named)) return Named;
            }
        } catch(COMException) { }
        try {
            Owner=BoundaryPersistentObject(Document,Sketch) as IFeature;
            if(Owner!=null && Owner.GetSpecificFeature2() is ISketch) return Owner;
        } catch(COMException) { }
        var Candidates=new Dictionary<int,IFeature>();
        try {
            var Attempts=new List<string>();
            foreach(var Observation in BoundaryFeatureSnapshot(Document,Attempts,RequireInventory:false)) {
                try {
                    var Feature=Observation.Handle;
                    var Specific=Feature.GetSpecificFeature2() as ISketch;
                    if(Specific==null) continue;
                    if((HasSpecification && BoundarySketchSpecificationMatches(Document,Name,Type,Kind,Feature))
                        || BoundaryObjectMatches(Document,Sketch,Specific))
                        Candidates[Feature.GetID()]=Feature;
                } catch(COMException) { }
                catch(InvalidComObjectException) { }
            }
        } catch(COMException) { }
        if(Candidates.Count==1) return Candidates.Values.Single();
        if(Candidates.Count>1) return null;
        try {
            var Selected=BoundarySelectedObject(Document,Sketch) as IFeature;
            if(Selected!=null && Selected.GetSpecificFeature2() is ISketch) return Selected;
        } catch(COMException) { }
        return null;
    }
    bool BoundarySketchMatches(IModelDoc2 Document,ISketch Source,IFeature Profile,ISketch Sketch)
    {
        if(Source==null) return false;
        var DirectOwner=Source as IFeature;
        if(DirectOwner!=null) return DirectOwner.GetID()==Profile.GetID();
        if(BoundaryObjectMatches(Document,Source,Sketch)) return true;
        var Owner=BoundarySketchOwner(Document,Source);
        if(Owner!=null) return Owner.GetID()==Profile.GetID();
        if(BoundaryObjectMatches(Document,Source,Profile) || BoundarySketchSelectionMatches(Document,Source,Profile)) return true;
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
                var Specification=BoundarySelectedSpecification(Current,1);
                Name=Specification.Item1; Type=Specification.Item2; SelectionType=Specification.Item3;
                return !String.IsNullOrEmpty(Name) && !String.IsNullOrEmpty(Type);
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
            if(Type==ExpectedType) {
                var Part=NativeCast<IPartDoc>(Document);
                var Named=Part.FeatureByName(Name) as IFeature;
                if(Named!=null && Named.GetID()==Profile.GetID()
                    && Named.GetTypeName2()==Profile.GetTypeName2()
                    && Named.GetSpecificFeature2() is ISketch) return true;
            }
        } catch(COMException) { }
        catch(InvalidComObjectException) { }
        try {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            var Specific=Profile.GetSpecificFeature2() as ISketch;
            string ExpectedName,ExpectedType;
            int ExpectedKind;
            return Specific!=null && Selection.GetSelectByIdSpecification(Specific,out ExpectedName,out ExpectedType,out ExpectedKind)
                && Name==ExpectedName && Type==ExpectedType && SelectionType==ExpectedKind;
        } catch(COMException) { return false; }
        catch(InvalidComObjectException) { return false; }
    }
    bool BoundarySelectSource(IModelDoc2 Document,ISelectionMgr Selection,object Source,bool Append)
    {
        int Before=Selection.GetSelectedObjectCount2(-1);
        try {
            if(BoundarySelectTypedSource(Selection,Source,Append)) return true;
        } catch(COMException) { }
        if(Selection.GetSelectedObjectCount2(-1)!=Before) return false;
        var Segment=Source as ISketchSegment;
        if(Segment!=null) {
            var QualifiedName=BoundarySegmentSelectionName(Selection,Segment,null);
            if(QualifiedName==null) return false;
            var Point=SketchSegmentPickPoint(Segment)??new double[3];
            return Point.Length==3 && Point.All(CurveFinite)
                && ReselectBoundarySegment(Document,Selection,QualifiedName,Point,Append,0);
        }
        try {
            string Name,Type;
            int Kind;
            return Selection.GetSelectByIdSpecification(Source,out Name,out Type,out Kind)
                && !String.IsNullOrEmpty(Name) && !String.IsNullOrEmpty(Type)
                && Document.Extension.SelectByID2(Name,Type,0,0,0,Append,0,null,0);
        } catch(COMException) { return false; }
    }
    bool BoundarySelectTypedSource(ISelectionMgr Selection,object Source,bool Append)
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
        return Entity!=null && Entity.Select4(Append,Data);
    }
    static object[] BoundarySourceMembers(object Source)
    {
        if(!(Source is System.Array)) return new[]{Source};
        var Members=Array(Source);
        return Members.Length==0?new object[]{null}:Members.SelectMany(BoundarySourceMembers).ToArray();
    }
    bool BoundaryReadSourceSelection(IModelDoc2 Document,ISelectionMgr Selection,object Source,Func<ISelectionMgr,bool> Read,Func<bool> Verify=null)
    {
        if(Source==null) return false;
        var Group=Source is System.Array?BoundarySourceMembers(Source):null;
        if(Group!=null && (Group.Length==0 || Group.Any(Member=>Member==null))) return false;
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
            catch(InvalidComObjectException) { }
            finally {
                try {
                    if(Selection.EnableContourSelection!=PriorContourSelection)
                        Selection.EnableContourSelection=PriorContourSelection;
                } finally { Selection.ResumeSelectionList2(false); }
            }
            try {
                if(ReadOk && (Verify==null || Verify())) return true;
            } catch(COMException) { }
            catch(InvalidComObjectException) { }
        }
        return false;
    }
    object BoundarySelectedObject(IModelDoc2 Document,object Source,bool AllowGroup=false)
    {
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        object Selected=null, Fallback=null;
        Tuple<string,string,int,double,double,double>[] Specifications=null;
        bool Read=BoundaryReadSourceSelection(Document,Selection,Source,Current=> {
            int Count=Current.GetSelectedObjectCount2(-1);
            if(Count==0 || (!AllowGroup && Count!=1)) return false;
            var Members=Enumerable.Range(1,Count).Select(Index=>BoundarySelectionHandle(Current,Index)).ToArray();
            if(Members.SelectMany(BoundarySourceMembers).All(Member=>Member!=null)) {
                Selected=Count==1?Members[0]:Members;
                if(Members.SelectMany(BoundarySourceMembers).All(Member=>!BoundaryOpaqueSource(Member))) return true;
                if(Fallback==null) Fallback=Selected;
            }
            var Names=Enumerable.Range(1,Count).Select(Index=>BoundaryReselectionSpecification(Current,Index)).ToArray();
            if(Names.All(Name=>Name!=null) && Names.Distinct().Count()==Count) Specifications=Names;
            return false;
        });
        if(Read) return Selected;
        return BoundaryReselectSpecifications(Document,Selection,Specifications)??Fallback;
    }
    object BoundaryReselectSpecifications(IModelDoc2 Document,ISelectionMgr Selection,Tuple<string,string,int,double,double,double>[] Specifications,Action<object> Observe=null)
    {
        if(Specifications==null || Specifications.Length==0 || Specifications.Any(Item=>Item==null
            || (!String.IsNullOrEmpty(Item.Item1)
                && (Item.Item3==(int)swSelectType_e.swSelSKETCHSEGS || Item.Item3==(int)swSelectType_e.swSelEXTSKETCHSEGS)
                && !BoundaryQualifiedSegment(Item.Item1,Item.Item3)))) return null;
        bool PriorContourSelection=Selection.EnableContourSelection;
        Selection.SuspendSelectionList();
        try {
            if(Specifications.Any(Item=>Item.Item3==(int)swSelectType_e.swSelSKETCHCONTOUR
                || Item.Item3==(int)swSelectType_e.swSelSKETCHREGION))
                Selection.EnableContourSelection=true;
            for(int Index=0;Index<Specifications.Length;Index++) {
                var Specification=Specifications[Index];
                var Point=new[]{Specification.Item4,Specification.Item5,Specification.Item6};
                bool Selected=BoundaryQualifiedSegment(Specification.Item1,Specification.Item3)
                    ?ReselectBoundarySegment(Document,Selection,Specification.Item1,Point,Index!=0,0)
                    :Document.Extension.SelectByID2(Specification.Item1,Specification.Item2,Point[0],Point[1],Point[2],Index!=0,0,null,0);
                if(!Selected) return null;
            }
            if(Selection.GetSelectedObjectCount2(-1)!=Specifications.Length) return null;
            var Resolved=new object[Specifications.Length];
            for(int Index=0;Index<Resolved.Length;Index++) {
                var Expected=Specifications[Index];
                var Actual=BoundaryReselectionSpecification(Selection,Index+1);
                if(Actual==null || Actual.Item1!=Expected.Item1) return null;
                bool SegmentAlias=BoundaryQualifiedSegment(Expected.Item1,Expected.Item3)
                    && BoundaryQualifiedSegment(Actual.Item1,Actual.Item3);
                if((!SegmentAlias && (Actual.Item2!=Expected.Item2 || Actual.Item3!=Expected.Item3))
                    || (String.IsNullOrEmpty(Expected.Item1)
                        && !BoundaryPointMatches(new[]{Actual.Item4,Actual.Item5,Actual.Item6},new[]{Expected.Item4,Expected.Item5,Expected.Item6}))) return null;
                Resolved[Index]=BoundarySelectionHandle(Selection,Index+1);
                if(BoundarySourceMembers(Resolved[Index]).Any(Member=>Member==null || BoundaryOpaqueSource(Member))) return null;
            }
            object Source=Resolved.Length==1?Resolved[0]:Resolved;
            if(Observe!=null) Observe(Source);
            return Source;
        } catch(COMException) { return null; }
        catch(InvalidComObjectException) { return null; }
        finally {
            try {
                if(Selection.EnableContourSelection!=PriorContourSelection)
                    Selection.EnableContourSelection=PriorContourSelection;
            } finally { Selection.ResumeSelectionList2(false); }
        }
    }
    static Tuple<string,string,int,double,double,double> BoundaryReselectionSpecification(ISelectionMgr Selection,int Slot,Tuple<string,string,int> Named=null)
    {
        Named=Named??BoundarySelectedSpecification(Selection,Slot);
        if(!String.IsNullOrEmpty(Named.Item1) && !String.IsNullOrEmpty(Named.Item2)) {
            if(Named.Item3==(int)swSelectType_e.swSelSKETCHSEGS || Named.Item3==(int)swSelectType_e.swSelEXTSKETCHSEGS
                || Named.Item3==(int)swSelectType_e.swSelSKETCHCONTOUR || Named.Item3==(int)swSelectType_e.swSelSKETCHREGION) {
                var Point=NetBlendPickPoint(Selection,Slot);
                if(Point!=null) return Tuple.Create(Named.Item1,Named.Item2,Named.Item3,Point[0],Point[1],Point[2]);
            }
            return Tuple.Create(Named.Item1,Named.Item2,Named.Item3,0d,0d,0d);
        }
        string Name,Type;
        int Kind;
        double X,Y,Z;
        if(!Selection.GetSelectionSpecification(Slot,out Name,out Type,out Kind,out X,out Y,out Z)
            || !String.IsNullOrEmpty(Name) || String.IsNullOrEmpty(Type) || Kind!=Named.Item3
            || !CurveFinite(X) || !CurveFinite(Y) || !CurveFinite(Z)) return null;
        return Tuple.Create("",Type,Kind,X,Y,Z);
    }
    bool[] BoundaryReselectedProfileMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches)
    {
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Matches=BoundarySourceSpecificationMatches(Document,Selection,Source,Profiles,Sketches);
        if(Matches.Any(Value=>Value)) return Matches;
        object[] Members=null;
        bool[] GeometryMatches=null;
        bool Read=BoundaryReadSourceSelection(Document,Selection,Source,Current=> {
            int Count=Current.GetSelectedObjectCount2(-1);
            Matches=BoundarySelectionSpecification(Document,Current,Enumerable.Range(1,Count).ToArray(),Profiles,Sketches);
            if(Matches.Any(Value=>Value)) return true;
            Members=Enumerable.Range(1,Count)
                .Select(Index=>BoundarySelectionHandle(Current,Index)).ToArray();
            if(Members.SelectMany(BoundarySourceMembers).Any(Member=>Member==null)) return false;
            Matches=BoundaryLiveSketchProfileMatches(Document,Members,Profiles,Sketches,false);
            if(Matches.Any(Value=>Value)) return true;
            GeometryMatches=BoundaryLineProfileMatches(Members.Length==1?Members[0]:Members,Sketches,false);
            return true;
        },()=> {
            if(Matches.Any(Value=>Value)) return true;
            Matches=BoundaryNativeProfileMatches(Document,Members,Profiles,Sketches);
            if(!Matches.Any(Value=>Value)) Matches=GeometryMatches;
            return Matches.Any(Value=>Value);
        });
        if(Read) return Matches;
        var Group=BoundarySourceMembers(Source);
        var Resolved=Group.Select(Member=>BoundarySelectedObject(Document,Member,AllowGroup:true)??Member).ToArray();
        if(Resolved.Length>0 && Resolved.All(Member=>Member!=null)) {
            object ResolvedSource=Resolved.Length==1?Resolved[0]:Resolved;
            Matches=BoundaryNativeProfileMatches(Document,ResolvedSource,Profiles,Sketches);
            return Matches.Any(Value=>Value)?Matches:BoundaryLineProfileMatches(ResolvedSource,Sketches,false);
        }
        return new bool[Profiles.Length];
    }
    static Tuple<string,string,int> BoundarySelectedSpecification(ISelectionMgr Selection,int Slot)
    {
        string Name=null,Type=null;
        int Kind=0;
        try {
            string SelectedName,SelectedType; int SelectedKind; double X,Y,Z;
            if(Selection.GetSelectionSpecification(Slot,out SelectedName,out SelectedType,out SelectedKind,out X,out Y,out Z)) {
                Name=SelectedName; Type=SelectedType; Kind=SelectedKind;
            }
        } catch(COMException) { }
        if(Kind==0) Kind=Selection.GetSelectedObjectType3(Slot,-1);
        bool Segment=Kind==(int)swSelectType_e.swSelSKETCHSEGS || Kind==(int)swSelectType_e.swSelEXTSKETCHSEGS;
        if(!Segment && !String.IsNullOrEmpty(Name) && !String.IsNullOrEmpty(Type)) return Tuple.Create(Name,Type,Kind);
        object Source=BoundarySelectionHandle(Selection,Slot);
        if(Source==null) return Tuple.Create(Name,Type,Kind);
        if(Segment && !BoundaryQualifiedSegment(Name,Kind)) {
            string Qualified=BoundarySegmentSelectionName(Selection,Source as ISketchSegment,null);
            if(BoundarySpecificationNameMatches(Name,Qualified,true)) Name=Qualified;
        }
        if(String.IsNullOrEmpty(Name) || String.IsNullOrEmpty(Type) || (Segment && !BoundaryQualifiedSegment(Name,Kind))) {
            try {
                string SourceName,SourceType; int SourceKind;
                if(Selection.GetSelectByIdSpecification(Source,out SourceName,out SourceType,out SourceKind)
                    && (SourceKind==Kind || (Segment && BoundaryQualifiedSegment(SourceName,SourceKind)))
                    && !String.IsNullOrEmpty(SourceType) && BoundarySpecificationNameMatches(Name,SourceName,Segment)) {
                    Name=SourceName; Type=SourceType; Kind=SourceKind;
                }
            } catch(COMException) { }
            catch(InvalidComObjectException) { }
            if(Kind==(int)swSelectType_e.swSelSKETCHES && (String.IsNullOrEmpty(Name) || String.IsNullOrEmpty(Type))) {
                var Feature=Source as IFeature;
                if(Feature!=null) {
                    try {
                        string FeatureType;
                        string FeatureName=Feature.GetNameForSelection(out FeatureType);
                        if(!String.IsNullOrEmpty(FeatureName) && !String.IsNullOrEmpty(FeatureType)
                            && (String.IsNullOrEmpty(Name) || Name==FeatureName)) {
                            Name=FeatureName; Type=FeatureType;
                        }
                    } catch(COMException) { }
                }
            }
        }
        return Tuple.Create(Name,Type,Kind);
    }
    static bool BoundarySpecificationNameMatches(string Observed,string Recovered,bool Segment)
    {
        if(String.IsNullOrEmpty(Recovered)) return false;
        if(String.IsNullOrEmpty(Observed) || String.Equals(Observed,Recovered,StringComparison.Ordinal)) return true;
        return Segment && Observed.IndexOf('@')<0 && Recovered.StartsWith(Observed+"@",StringComparison.Ordinal)
            && Recovered.Length>Observed.Length+1;
    }
    bool[] BoundarySelectionSpecification(IModelDoc2 Document,ISelectionMgr Selection,int[] Slots,IFeature[] Profiles,ISketch[] Sketches,bool AllowRepresentative=false)
    {
        var Specifications=new List<Tuple<string,string,int>>();
        try {
            foreach(int Slot in Slots) Specifications.Add(BoundarySelectedSpecification(Selection,Slot));
        } catch(COMException) { return new bool[Profiles.Length]; }
        catch(InvalidComObjectException) { return new bool[Profiles.Length]; }
        return BoundaryProfileSpecificationMatches(Document,Selection,Specifications,Profiles,Sketches,AllowRepresentative);
    }
    bool[] BoundarySourceSpecificationMatches(IModelDoc2 Document,ISelectionMgr Selection,object Source,IFeature[] Profiles,ISketch[] Sketches,bool AllowRepresentative=false)
    {
        var Specifications=new List<Tuple<string,string,int>>();
        foreach(var Member in BoundarySourceMembers(Source)) {
            if(Member==null) return new bool[Profiles.Length];
            try {
                var Segment=Member as ISketchSegment;
                if(Segment!=null) {
                    string QualifiedName=BoundarySegmentSelectionName(Selection,Segment,null);
                    int SegmentKind=(int)swSelectType_e.swSelEXTSKETCHSEGS;
                    if(!BoundaryQualifiedSegment(QualifiedName,SegmentKind)) return new bool[Profiles.Length];
                    Specifications.Add(Tuple.Create(QualifiedName,"EXTSKETCHSEGMENT",SegmentKind));
                    continue;
                }
                string Name,Type;
                int Kind;
                if(!Selection.GetSelectByIdSpecification(Member,out Name,out Type,out Kind)
                    || String.IsNullOrEmpty(Name) || String.IsNullOrEmpty(Type)) return new bool[Profiles.Length];
                Specifications.Add(Tuple.Create(Name,Type,Kind));
            } catch(COMException) { return new bool[Profiles.Length]; }
            catch(InvalidComObjectException) { return new bool[Profiles.Length]; }
        }
        return BoundaryProfileSpecificationMatches(Document,Selection,Specifications,Profiles,Sketches,AllowRepresentative);
    }
    bool[] BoundaryProfileSpecificationMatches(IModelDoc2 Document,ISelectionMgr Selection,List<Tuple<string,string,int>> Specifications,IFeature[] Profiles,ISketch[] Sketches,bool AllowRepresentative)
    {
        if(Specifications.Count==1 && Specifications[0].Item3==(int)swSelectType_e.swSelSKETCHES) {
            var Specification=Specifications[0];
            return Profiles.Select(Profile=>BoundarySketchSpecificationMatches(Document,Specification.Item1,Specification.Item2,Specification.Item3,Profile)).ToArray();
        }
        if(Specifications.Count==0 || Specifications.Any(Item=>!BoundaryQualifiedSegment(Item.Item1,Item.Item3)))
            return new bool[Profiles.Length];
        var ActualNames=new HashSet<string>(Specifications.Select(Item=>Item.Item1),StringComparer.Ordinal);
        if(ActualNames.Count!=Specifications.Count) return new bool[Profiles.Length];
        return Sketches.Select((Sketch,Index)=> {
            try {
                var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().Where(Segment=>!Segment.ConstructionGeometry).ToArray();
                if(Segments.Length<Specifications.Count || (!AllowRepresentative && Segments.Length!=Specifications.Count)) return false;
                var Equalities=Specifications.Select(Specification=>Segments.Select(Segment=>
                    BoundarySegmentNameMatches(Document,Selection,Specification.Item1,Segment,Profiles[Index])).ToArray()).ToArray();
                return UniqueBoundaryAssignment(Equalities)!=null;
            } catch(COMException) { return false; }
            catch(InvalidComObjectException) { return false; }
        }).ToArray();
    }
    bool BoundarySegmentIDMatches(ISketchSegment Source,ISketchSegment Expected)
    {
        var Identity=BoundarySegmentIdentity(Source);
        return Identity!=null && Identity.Equals(BoundarySegmentIdentity(Expected));
    }
    static Tuple<int,int,int> BoundarySegmentIdentity(ISketchSegment Segment)
    {
        int Type=Segment.GetType();
        var ID=Array(Segment.GetID());
        return ID.Length==2?Tuple.Create(Type,Convert.ToInt32(ID[0]),Convert.ToInt32(ID[1])):null;
    }
    bool BoundarySegmentMatches(IModelDoc2 Document,ISketchSegment Source,ISketchSegment Expected,IFeature Profile,ISketch Sketch)
    {
        if(Source.GetType()!=Expected.GetType()) return false;
        var SourceID=BoundarySegmentIdentity(Source);
        var ExpectedID=BoundarySegmentIdentity(Expected);
        bool SameID=SourceID!=null && SourceID.Equals(ExpectedID);
        if(SourceID!=null && ExpectedID!=null && !SameID) return false;
        var SourceSketch=Source.GetSketch();
        if(SameID && BoundaryObjectMatches(Document,SourceSketch,Sketch)) return true;
        var Owner=BoundarySketchOwner(Document,SourceSketch);
        if(Owner!=null) return Owner.GetID()==Profile.GetID() && SameID;
        if(BoundaryObjectMatches(Document,Source,Expected,Profile)) return true;
        return SameID && BoundarySketchMatches(Document,SourceSketch,Profile,Sketch);
    }
    bool BoundaryMembersMatch(IModelDoc2 Document,ISketch Owner,object MembersValue,IFeature Profile,ISketch Sketch,ISketchSegment[] Segments)
    {
        var Members=BoundarySourceMembers(MembersValue);
        if(Members.Length==0 || Members.Any(Member=>Member==null)) return false;
        var Resolved=new List<ISketchSegment>();
        foreach(var Member in Members) {
            var Segment=Member as ISketchSegment;
            if(Segment!=null) {
                Resolved.Add(Segment);
                continue;
            }
            var Source=BoundaryPersistentSource(Document,Member);
            if(BoundarySourceMembers(Source).Any(Item=>!(Item is ISketchSegment)))
                Source=BoundarySelectedObject(Document,Member,AllowGroup:true);
            var Recovered=BoundarySourceMembers(Source);
            if(Recovered.Any(Item=>!(Item is ISketchSegment))) return false;
            var RecoveredSegments=Recovered.Cast<ISketchSegment>().ToArray();
            if(RecoveredSegments.Any(Item=>!Segments.Any(Expected=>BoundarySegmentMatches(Document,Item,Expected,Profile,Sketch))))
                return false;
            Resolved.AddRange(RecoveredSegments);
        }
        if(Resolved.Count!=Segments.Length) return false;
        bool SameOwner=BoundarySketchMatches(Document,Owner,Profile,Sketch);
        if(SameOwner) {
            var ActualIDs=Resolved.Select(BoundarySegmentIdentity).ToArray();
            var ExpectedIDs=Segments.Select(BoundarySegmentIdentity).ToArray();
            if(ActualIDs.All(ID=>ID!=null) && ExpectedIDs.All(ID=>ID!=null))
                return UniqueBoundaryAssignment(ActualIDs.Select(ID=>ExpectedIDs.Select(Expected=>ID.Equals(Expected)).ToArray()).ToArray())!=null;
        }
        Func<ISketchSegment,ISketchSegment,bool> Matches=(Member,Expected)=>SameOwner
            ?(BoundarySegmentIDMatches(Member,Expected) || BoundaryObjectMatches(Document,Member,Expected)):BoundarySegmentMatches(Document,Member,Expected,Profile,Sketch);
        return UniqueBoundaryAssignment(Resolved.Select(Member=>Segments.Select(Expected=>Matches(Member,Expected)).ToArray()).ToArray())!=null;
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
        foreach(var Edges in BoundaryContourEdgeSets(Sketch,Contours)) yield return Edges;
    }
    static IEnumerable<IEdge[]> BoundaryContourEdgeSets(ISketch Sketch,ISketchContour[] Contours)
    {
        if(Contours.Length==0) yield break;
        int Count=0;
        IEdge[] ContourEdges=null;
        try {
            var Counts=Contours.Select(Contour=>Contour.GetEdgesCount()).ToArray();
            if(Counts.All(Value=>Value>0)) {
                Count=Counts.Sum();
                var Sets=Contours.Select(Contour=>Array(Contour.GetEdges()).Select(Edge=>Edge as IEdge).ToArray()).ToArray();
                if(Sets.Select(Edges=>Edges.Length).SequenceEqual(Counts))
                    ContourEdges=Sets.SelectMany(Edges=>Edges).ToArray();
            }
        }
        catch(COMException) { }
        if(ContourEdges!=null && ContourEdges.All(Edge=>Edge!=null)) yield return ContourEdges;
        if(Contours.Length==1) {
            IEdge[] ModelEdges=null;
            int EdgeCount=0;
            try {
                var Transform=Sketch.ModelToSketchTransform;
                var Inverse=Transform==null?null:Transform.IInverse();
                EdgeCount=Sketch.GetContourEdgeCount();
                if(Inverse!=null && EdgeCount>0)
                    ModelEdges=Array(Sketch.GetContourEdges(Inverse.ArrayData)).Select(Edge=>Edge as IEdge).ToArray();
            } catch(COMException) { }
            if(ModelEdges!=null && ModelEdges.Length==EdgeCount && ModelEdges.All(Edge=>Edge!=null)) {
                if(Count==0) Count=EdgeCount;
                yield return ModelEdges;
            }
        }
        if(Count<=0) yield break;
        IEdge[] RegionEdges=null;
        try {
            if(Contours.All(Contour=>Contour.IsClosed())) {
                var Regions=Array(Sketch.GetSketchRegions()).Select(Region=>Region as ISketchRegion).ToArray();
                if(Regions.Length==1 && Regions[0]!=null && Regions[0].GetEdgesCount()==Count)
                    RegionEdges=Array(Regions[0].GetEdges()).Select(Edge=>Edge as IEdge).ToArray();
            }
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
        if(Source is ICurve && Selected is IEdge
            && BoundaryEdgeSourceMatches(Document,Source,(IEdge)Selected)) return true;
        if(Selected is ICurve && Source is IEdge
            && BoundaryEdgeSourceMatches(Document,Selected,(IEdge)Source)) return true;
        try {
            if(Source is ISketchSegment && Selected is ISketchSegment) {
                var Left=(ISketchSegment)Source; var Right=(ISketchSegment)Selected;
                return BoundarySegmentIDMatches(Left,Right)
                    && BoundaryObjectMatches(Document,Left.GetSketch(),Right.GetSketch());
            }
            if(Source is ICurve && Selected is ISketchSegment
                && BoundaryObjectMatches(Document,Source,((ISketchSegment)Selected).GetCurve())) return true;
            if(Selected is ICurve && Source is ISketchSegment
                && BoundaryObjectMatches(Document,Selected,((ISketchSegment)Source).GetCurve())) return true;
        } catch(COMException) { }
        if(!(Source is ICurve || Source is IEdge || Selected is ICurve || Selected is IEdge)) return false;
        return BoundaryLinesMatch(BoundaryLineEndpoints(Source),BoundaryLineEndpoints(Selected));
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
        Sources=BoundarySourceMembers(Sources);
        if(Sources.Length==1) return BoundaryProfileMatches(Document,Sources[0],Profile,Sketch);
        var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().Where(Item=>!Item.ConstructionGeometry).ToArray();
        if(Sources.Length==0 || Segments.Length==0) return false;
        Func<object,ISketchSegment,bool> SegmentMatches=(Source,Segment)=>Source is ISketchSegment
            ?BoundarySegmentMatches(Document,(ISketchSegment)Source,Segment,Profile,Sketch)
            :BoundaryObjectMatches(Document,Source,Segment) || BoundaryObjectMatches(Document,Source,Segment.GetCurve());
        if(Sources.Length==Segments.Length
            && UniqueBoundaryAssignment(Sources.Select(Source=>Segments.Select(Segment=>SegmentMatches(Source,Segment)).ToArray()).ToArray())!=null) return true;
        if(BoundarySelectionGroupMatches(Document,Sources,Segments)) return true;
        var Contours=Array(Sketch.GetSketchContours()).Cast<ISketchContour>().ToArray();
        foreach(var Edges in BoundaryProfileEdgeSets(Document,Profile,Sketch,Segments,Contours)) {
            if(BoundarySelectionGroupMatches(Document,Sources,Edges)) return true;
            if(Sources.Length!=Segments.Length) continue;
            Func<object,ISketchSegment,bool> Matches=(Source,Segment)=>SegmentMatches(Source,Segment)
                || Edges.Any(Edge=>BoundaryEdgeSourceMatches(Document,Source,Edge)
                        && BoundaryObjectMatches(Document,Edge.GetCurve(),Segment.GetCurve()));
            if(UniqueBoundaryAssignment(Sources.Select(Source=>Segments.Select(Segment=>Matches(Source,Segment)).ToArray()).ToArray())!=null) return true;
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
        return Indexed.Select(Group=>Group.Select(Slot=>Slot.Index).ToArray()).ToArray();
    }
    void BoundarySelectedSourcePartitions(IModelDoc2 Document,object[] Members,object[][] Selected,int Offset,List<object> Current,List<object[]> Results)
    {
        int Remaining=Selected.Length-Current.Count;
        if(Remaining==0) {
            if(Offset==Members.Length) Results.Add(Current.ToArray());
            return;
        }
        var SelectionGroup=Selected[Current.Count];
        for(int Length=1;Length<=Members.Length-Offset-Remaining+1 && Results.Count<2;Length++) {
            if(Remaining==1 && Offset+Length!=Members.Length) continue;
            var Group=Members.Skip(Offset).Take(Length).ToArray();
            if(!BoundaryReadbackGroupMatches(Document,Group,SelectionGroup)) continue;
            Current.Add(Length==1?Group[0]:Group);
            BoundarySelectedSourcePartitions(Document,Members,Selected,Offset+Length,Current,Results);
            Current.RemoveAt(Current.Count-1);
        }
    }
    object[] BoundarySelectedSourcePartition(IModelDoc2 Document,object[] Members,object[][] Selected)
    {
        if(Selected.Length==0 || Selected.Any(Group=>Group.Length==0 || Group.Any(Item=>Item==null))) return null;
        var Results=new List<object[]>();
        try { BoundarySelectedSourcePartitions(Document,Members,Selected,0,new List<object>(),Results); }
        catch(COMException) { return null; }
        catch(InvalidComObjectException) { return null; }
        return Results.Count==1?Results[0]:null;
    }
    int[][] BoundaryDirectionEqualities(IModelDoc2 Document,IBoundaryBossFeatureData Data,int Direction,BoundaryProfileIdentity[] ProfileIdentities)
    {
        int Count=Data.GetCurvesCount(Direction);
        if(Count>1) {
            int Influence=Direction==0?Data.D1CurveInfluence:Data.D2CurveInfluence;
            Check(Influence==NetBlendGlobalInfluence,"Boundary direction influence differs: direction="+Direction
                +" curves="+Count+" expected="+NetBlendGlobalInfluence+" observed="+Influence);
        }
        object[] Sources=null;
        Exception CurveReadError=null;
        try {
            Sources=CurveItems(Direction==0?Data.D1Curves:Data.D2Curves).Select(NormalizeBoundaryCurveSource).ToArray();
        } catch(COMException Error) { CurveReadError=Error; }
        catch(InvalidComObjectException Error) { CurveReadError=Error; }
        var ResolvedProfiles=new Lazy<Tuple<IFeature,ISketch>[]>(()=>BoundaryProfilesInRollback(Document,ProfileIdentities));
        int[][] Groups=new int[0][];
        object[][] SelectedGroups=new object[0][];
        Func<Tuple<object,bool[],bool>[]> CapturedSelections;
        try {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            Groups=BoundaryDirectionSlots(Selection,Direction,Count);
            SelectedGroups=Groups.Select(Group=>Group.Select(Slot=>BoundarySelectionHandle(Selection,Slot)).ToArray()).ToArray();
            CapturedSelections=CaptureBoundaryDirectionSelections(Document,Direction,Count,()=>ResolvedProfiles.Value,true);
        } catch(COMException Error) {
            CapturedSelections=()=> { throw new InvalidOperationException("Cannot capture native boundary direction selections: direction="+Direction,Error); };
        } catch(InvalidComObjectException Error) {
            CapturedSelections=()=> { throw new InvalidOperationException("Cannot capture native boundary direction selections: direction="+Direction,Error); };
        } catch(InvalidOperationException Error) {
            CapturedSelections=()=> { throw new InvalidOperationException("Conflicting native boundary direction selections: direction="+Direction,Error); };
        }
        var Profiles=ResolvedProfiles.Value.Select(Item=>Item.Item1).ToArray();
        var Sketches=ResolvedProfiles.Value.Select(Item=>Item.Item2).ToArray();
        var RetainedSelections=new Lazy<Tuple<object,bool[],bool>[]>(CapturedSelections);
        Func<Tuple<object,bool[],bool>[]> ResolveSelections=()=>RetainedSelections.Value;
        if(CurveReadError!=null) {
            if(Count==0) return new int[0][];
            var Selections=ResolveSelections();
            Check(Selections.Length==Count && Selections.All(Item=>!Item.Item3 && Item.Item2.Count(Value=>Value)==1)
                && UniqueBoundaryAssignment(Selections.Select(Item=>Item.Item2).ToArray())!=null,
                "Boundary curve array unavailable without complete native direction selections: direction="+Direction
                +" curves="+Count+" error="+CurveReadError.Message);
            return BoundaryProfileEqualities(Document,new object[Count],Profiles,Sketches,Direction,ResolveSelections);
        }
        while(Sources.Length!=Count && Sources.Length==1 && Sources[0] is System.Array)
            Sources=Array(Sources[0]);
        if(Sources.SelectMany(BoundarySourceMembers).All(Member=>Member==null))
            return BoundaryProfileEqualities(Document,new object[Count],Profiles,Sketches,Direction,ResolveSelections);
        if(Sources.Length==Count) {
            Sources=Sources.Select(Source=>BoundarySourceMembers(Source).All(Member=>Member==null)?null:Source).ToArray();
            return BoundaryProfileEqualities(Document,Sources,Profiles,Sketches,Direction,ResolveSelections);
        }
        var Members=Sources.SelectMany(BoundarySourceMembers).ToArray();
        if(Members.Any(Member=>Member==null))
            return BoundaryPartitionSources(Document,Sources,Count,Profiles,Sketches,Direction,
                "incomplete curve array: direction="+Direction+" curves="+Count+" array_entries="+Sources.Length,ResolveSelections());

        string Context="direction="+Direction+" curves="+Count+" array_entries="+Sources.Length
            +" members="+Members.Length+" selection_groups="+Json.Serialize(Groups);
        if(SelectedGroups.Length!=Count)
            return BoundaryPartitionSources(Document,Sources,Count,Profiles,Sketches,Direction,Context,ResolveSelections());
        if(SelectedGroups.SelectMany(Group=>Group).SelectMany(BoundarySourceMembers).Any(Member=>Member==null))
            return BoundaryPartitionSources(Document,Sources,Count,Profiles,Sketches,Direction,Context,ResolveSelections());
        if(Sources.Any(Source=>Source is System.Array))
            return BoundaryGroupedDirectionEqualities(Document,Sources,SelectedGroups,Count,Profiles,Sketches,Direction,Context,ResolveSelections);
        if(Groups.Sum(Group=>Group.Length)!=Members.Length)
            return BoundaryGroupedDirectionEqualities(Document,Members,SelectedGroups,Count,Profiles,Sketches,Direction,Context,ResolveSelections);
        var Result=new object[Count];
        int Offset=0;
        for(int Curve=0;Curve<Count;Curve++) {
            var Selected=SelectedGroups[Curve];
            var Actual=Members.Skip(Offset).Take(Selected.Length).ToArray();
            if(!BoundaryReadbackGroupMatches(Document,Actual,Selected))
                return BoundaryGroupedDirectionEqualities(Document,Members,SelectedGroups,Count,Profiles,Sketches,Direction,
                    "selection member identity unresolved at curve="+Curve+" "+Context,ResolveSelections);
            Result[Curve]=Actual.Length==1?Actual[0]:Actual;
            Offset+=Actual.Length;
        }
        return BoundaryProfileEqualities(Document,Result,Profiles,Sketches,Direction,ResolveSelections);
    }
    int[][] BoundaryGroupedDirectionEqualities(IModelDoc2 Document,object[] Sources,object[][] SelectedGroups,int Count,IFeature[] Profiles,ISketch[] Sketches,int Direction,string Context,
        Func<Tuple<object,bool[],bool>[]> ResolveSelections)
    {
        var Grouped=BoundarySelectedSourcePartition(Document,Sources,SelectedGroups);
        return Grouped==null?BoundaryPartitionSources(Document,Sources,Count,Profiles,Sketches,Direction,Context,ResolveSelections())
            :BoundaryProfileEqualities(Document,Grouped,Profiles,Sketches,Direction,ResolveSelections);
    }
    static object NormalizeBoundaryCurveSource(object Source)
    {
        if(Source==null || Source==DBNull.Value) return null;
        if(Source is System.Array) return Array(Source).Select(NormalizeBoundaryCurveSource).ToArray();
        return Source;
    }
    sealed class BoundaryProfileIdentity
    {
        public readonly IFeature Handle;
        public readonly int ID;
        public readonly string Name;
        public readonly string Type;
        public readonly byte[] Reference;

        public BoundaryProfileIdentity(IModelDoc2 Document,IFeature Profile)
        {
            Handle=Profile;
            ID=Profile.GetID();
            Name=Profile.Name;
            Type=Profile.GetTypeName2();
            Reference=BoundaryPersistentReference(Document,Profile);
        }
    }
    static BoundaryProfileIdentity[] CaptureBoundaryProfileIdentities(IModelDoc2 Document,IFeature[] Profiles)
    {
        return Profiles.Select(Profile=>new BoundaryProfileIdentity(Document,Profile)).ToArray();
    }
    Tuple<IFeature,ISketch>[] BoundaryProfilesInRollback(IModelDoc2 Document,BoundaryProfileIdentity[] ProfileIdentities)
    {
        var Part=NativeCast<IPartDoc>(Document);
        return ProfileIdentities.Select(Identity=> {
            var Lookups=new List<KeyValuePair<string,Func<object>>>{
                new KeyValuePair<string,Func<object>>("Profile handle before rollback",()=>Identity.Handle)};
            if(Identity.Reference!=null)
                Lookups.Add(new KeyValuePair<string,Func<object>>("Persistent profile reference",()=>
                    ResolveBoundaryPersistentReference(Document,Identity.Reference)));
            Lookups.AddRange(BoundaryFeatureLookups(Part,Identity.ID,new[]{Identity.Name}));
            var Attempts=new List<string>();
            foreach(var Lookup in Lookups) {
                try {
                    var Profile=Lookup.Value() as IFeature;
                    if(Profile!=null && Profile.GetID()==Identity.ID && Profile.GetTypeName2()==Identity.Type) {
                        var Sketch=Profile.GetSpecificFeature2() as ISketch;
                        if(Sketch!=null) return Tuple.Create(Profile,Sketch);
                    }
                    Attempts.Add(Lookup.Key+": no matching sketch feature");
                } catch(COMException Error) { Attempts.Add(Lookup.Key+": "+Error.Message); }
                catch(InvalidComObjectException Error) { Attempts.Add(Lookup.Key+": "+Error.Message); }
            }
            foreach(var Observation in BoundaryFeatureSnapshot(Document,Attempts,RequireInventory:false)
                .Where(Item=>Item.ID==Identity.ID && Item.Type==Identity.Type)) {
                try {
                    var Profile=Observation.Handle;
                    if(Profile.GetID()==Identity.ID && Profile.GetTypeName2()==Identity.Type) {
                        var Sketch=Profile.GetSpecificFeature2() as ISketch;
                        if(Sketch!=null) return Tuple.Create(Profile,Sketch);
                    }
                    Attempts.Add("Feature inventory: matching identity has no sketch interface");
                } catch(COMException Error) { Attempts.Add("Feature inventory: "+Error.Message); }
                catch(InvalidComObjectException Error) { Attempts.Add("Feature inventory: "+Error.Message); }
            }
            throw new InvalidOperationException("Cannot recover boundary sketch in rollback: id="+Identity.ID+" name="+Identity.Name
                +" attempts="+Json.Serialize(Attempts));
        }).ToArray();
    }
    int[][] BoundaryPartitionSources(IModelDoc2 Document,object[] Members,int Count,IFeature[] Profiles,ISketch[] Sketches,int Direction,string Context,
        Tuple<object,bool[],bool>[] Selections)
    {
        if(Members.SelectMany(BoundarySourceMembers).Any(Member=>Member==null))
            Check(Selections.Length==Count,"Incomplete boundary curve array without complete native direction selections: "+Context);
        var Partitions=new List<int[]>();
        BoundaryProfilePartitions(Document,Members,0,Count,Profiles,Sketches,Selections,new List<int>(),new HashSet<int>(),Partitions);
        if(Partitions.Count==0 && Members.Any(Member=>Member is System.Array))
            BoundaryProfilePartitions(Document,Members.SelectMany(BoundarySourceMembers).ToArray(),0,Count,Profiles,Sketches,Selections,new List<int>(),new HashSet<int>(),Partitions);
        if(Partitions.Count==0 && Selections.Length==Count
            && Selections.All(Item=>!Item.Item3 && Item.Item2.Count(Value=>Value)==1)
            && UniqueBoundaryAssignment(Selections.Select(Item=>Item.Item2).ToArray())!=null) {
            BoundaryProfilePartitions(Document,Members,0,Count,Profiles,Sketches,Selections,new List<int>(),new HashSet<int>(),Partitions,AllowMissing:true);
            if(Partitions.Count==0 && Members.Any(Member=>Member is System.Array))
                BoundaryProfilePartitions(Document,Members.SelectMany(BoundarySourceMembers).ToArray(),0,Count,Profiles,Sketches,Selections,new List<int>(),new HashSet<int>(),Partitions,AllowMissing:true);
        }
        Check(Partitions.Count==1,"Boundary curve array has no unique ordered profile grouping: "+Context
            +" candidate_groupings="+Partitions.Count);
        return Partitions[0].Select(Target=>Enumerable.Range(0,Profiles.Length).Select(Index=>Index==Target
            ?(int)swObjectEquality.swObjectSame:(int)swObjectEquality.swObjectNotSame).ToArray()).ToArray();
    }
    void BoundaryProfilePartitions(IModelDoc2 Document,object[] Members,int Offset,int Remaining,IFeature[] Profiles,ISketch[] Sketches,Tuple<object,bool[],bool>[] Selections,List<int> Current,HashSet<int> UsedProfiles,List<int[]> Results,bool AllowMissing=false)
    {
        if(Remaining==0) {
            if(Offset==Members.Length) Results.Add(Current.ToArray());
            return;
        }
        int MinimumLength=AllowMissing?0:1;
        int MaximumLength=Members.Length-Offset-MinimumLength*(Remaining-1);
        for(int Length=MinimumLength;Length<=MaximumLength && Results.Count<2;Length++) {
            if(Remaining==1 && Offset+Length!=Members.Length) continue;
            object Source=Length==0?null:Length==1?Members[Offset]:Members.Skip(Offset).Take(Length).ToArray();
            bool[] Matches;
            if(BoundarySourceMembers(Source).Any(Member=>Member==null)) {
                var Selected=Current.Count<Selections.Length?Selections[Current.Count]:null;
                Matches=BoundaryIncompleteProfileMatches(Document,Source,Profiles,Sketches,Selected);
            } else {
                object Resolved;
                Matches=BoundarySourceMatches(Document,Source,Profiles,Sketches,out Resolved);
                if(Selections.Length>Current.Count)
                    Matches=BoundaryCorroboratedProfileMatches(Document,Resolved,Matches,Profiles,Sketches,Selections,Current.Count,
                        AllowOpaque:Selections.Length==Current.Count+Remaining
                            && Selections.All(Item=>!Item.Item3 && Item.Item2.Count(Value=>Value)==1)
                            && UniqueBoundaryAssignment(Selections.Select(Item=>Item.Item2).ToArray())!=null);
            }
            for(int Target=0;Target<Matches.Length && Results.Count<2;Target++) {
                if(!Matches[Target] || !UsedProfiles.Add(Target)) continue;
                Current.Add(Target);
                BoundaryProfilePartitions(Document,Members,Offset+Length,Remaining-1,Profiles,Sketches,Selections,Current,UsedProfiles,Results,AllowMissing);
                Current.RemoveAt(Current.Count-1);
                UsedProfiles.Remove(Target);
            }
        }
    }
    Func<Tuple<object,bool[],bool>[]> CaptureBoundaryDirectionSelections(IModelDoc2 Document,int Direction,int Count,Func<Tuple<IFeature,ISketch>[]> ResolveProfiles,bool AllowRepresentative)
    {
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var Groups=BoundaryDirectionSlots(Selection,Direction,Count);
        bool RecoverGroups=Groups.Length==0 && Count>0;
        int[] RecoveryIndices=null;
        if(RecoverGroups) {
            const int DirectionMask=4095, CurveIndexShift=13;
            var Slots=Enumerable.Range(1,Selection.GetSelectedObjectCount2(-1))
                .Select(Index=>new {Index,Mark=Selection.GetSelectedObjectMark(Index)})
                .Where(Slot=>Slot.Mark>0 && (Slot.Mark&DirectionMask)==Direction+1).ToArray();
            if(Slots.Length<Count) return ()=>new Tuple<object,bool[],bool>[0];
            RecoveryIndices=Slots.Select(Slot=>Slot.Mark>>CurveIndexShift).ToArray();
            Groups=Slots.Select(Slot=>new[]{Slot.Index}).ToArray();
        }
        var Captured=Groups.Select(Group=>Group.Select(Slot=> {
            var Handle=BoundarySelectionHandle(Selection,Slot);
            var Specification=NetBlendSelectionSpecification(Selection,Slot);
            Tuple<string,string,int,double,double,double> Reselection=null;
            try { Reselection=BoundaryReselectionSpecification(Selection,Slot,Specification); }
            catch(COMException) { }
            catch(InvalidComObjectException) { }
            return Tuple.Create(Handle,Specification,Reselection);
        }).ToArray()).ToArray();
        var ResolvedProfiles=ResolveProfiles();
        var Profiles=ResolvedProfiles.Select(Item=>Item.Item1).ToArray();
        var Sketches=ResolvedProfiles.Select(Item=>Item.Item2).ToArray();
        var LiveEvidence=Captured.Select(Group=>BoundaryCapturedDirectionEvidence(Document,Selection,Group,Profiles,Sketches,
            RecoverGroups || (AllowRepresentative && Group.Length==1))).ToArray();
        var RunEvidence=new Dictionary<Tuple<int,int>,Tuple<bool[],bool[],bool[],bool[]>>();
        if(RecoverGroups) {
            int MaximumLength=Captured.Length-Count+1;
            var PossibleTargets=LiveEvidence.Select(Evidence=> {
                var Matches=new[]{Evidence.Item1,Evidence.Item2,Evidence.Item3,Evidence.Item4}
                    .Where(Values=>Values.Any(Value=>Value)).ToArray();
                return Enumerable.Range(0,Profiles.Length).Select(Index=>Matches.All(Values=>Values[Index])).ToArray();
            }).ToArray();
            for(int Start=0;Start<Captured.Length;Start++) {
                RunEvidence.Add(Tuple.Create(Start,1),LiveEvidence[Start]);
                int CurveIndex=RecoveryIndices[Start];
                var Targets=PossibleTargets[Start];
                for(int Length=2;Length<=MaximumLength && Start+Length<=Captured.Length;Length++) {
                    int NextIndex=RecoveryIndices[Start+Length-1];
                    if(CurveIndex!=0 && NextIndex!=0 && CurveIndex!=NextIndex) break;
                    if(NextIndex!=0) CurveIndex=NextIndex;
                    var NextTargets=PossibleTargets[Start+Length-1];
                    Targets=Targets.Select((Value,Index)=>Value && NextTargets[Index]).ToArray();
                    if(!Targets.Any(Value=>Value)) break;
                    var Run=Captured.Skip(Start).Take(Length).SelectMany(Group=>Group).ToArray();
                    RunEvidence.Add(Tuple.Create(Start,Length),BoundaryCapturedDirectionEvidence(Document,Selection,Run,Profiles,Sketches));
                }
            }
        }
        return ()=>ResolveBoundaryDirectionSelections(Document,Selection,Direction,Count,Profiles,Sketches,AllowRepresentative,
            RecoverGroups,RecoveryIndices,Captured,LiveEvidence,RunEvidence);
    }
    Tuple<object,bool[],bool>[] ResolveBoundaryDirectionSelections(IModelDoc2 Document,ISelectionMgr Selection,int Direction,int Count,
        IFeature[] Profiles,ISketch[] Sketches,bool AllowRepresentative,bool RecoverGroups,int[] RecoveryIndices,
        Tuple<object,Tuple<string,string,int>,Tuple<string,string,int,double,double,double>>[][] Captured,Tuple<bool[],bool[],bool[],bool[]>[] LiveEvidence,
        Dictionary<Tuple<int,int>,Tuple<bool[],bool[],bool[],bool[]>> RunEvidence)
    {
        if(!RecoverGroups) {
            var Selections=Captured.Select((Group,Index)=>ReadCapturedBoundaryDirectionSelection(Document,Selection,Group,Profiles,Sketches,Direction,
                AllowRepresentative && Group.Length==1,LiveEvidence[Index])).ToArray();
            if(Selections.All(Item=>!Item.Item3)) {
                var Assignment=UniqueBoundaryAssignment(Selections.Select(Item=>Item.Item2).ToArray());
                if(Assignment!=null)
                    return Selections.Select((Item,Index)=>Tuple.Create(Item.Item1,Assignment[Index],Item.Item3)).ToArray();
            }
            return Selections;
        }

        var Runs=new List<List<Tuple<object,Tuple<string,string,int>,Tuple<string,string,int,double,double,double>>>>();
        var Targets=new List<int>();
        for(int Index=0;Index<Captured.Length;Index++) {
            var Observation=Captured[Index];
            var Member=ReadCapturedBoundaryDirectionSelection(Document,Selection,Observation,Profiles,Sketches,Direction,true,LiveEvidence[Index]);
            if(Member.Item2.Count(Value=>Value)!=1) return new Tuple<object,bool[],bool>[0];
            int Target=System.Array.IndexOf(Member.Item2,true);
            if(Targets.Count==0 || Targets[Targets.Count-1]!=Target) {
                if(Targets.Contains(Target)) return new Tuple<object,bool[],bool>[0];
                Targets.Add(Target);
                Runs.Add(new List<Tuple<object,Tuple<string,string,int>,Tuple<string,string,int,double,double,double>>>());
            }
            int CurveIndex=RecoveryIndices[Index];
            if(CurveIndex!=0 && CurveIndex!=Runs.Count) return new Tuple<object,bool[],bool>[0];
            Runs[Runs.Count-1].AddRange(Observation);
        }
        if(Runs.Count!=Count) return new Tuple<object,bool[],bool>[0];
        int Offset=0;
        var Recovered=new List<Tuple<object,bool[],bool>>();
        foreach(var Run in Runs) {
            Tuple<bool[],bool[],bool[],bool[]> Evidence;
            if(!RunEvidence.TryGetValue(Tuple.Create(Offset,Run.Count),out Evidence)) return new Tuple<object,bool[],bool>[0];
            Recovered.Add(ReadCapturedBoundaryDirectionSelection(Document,Selection,Run.ToArray(),Profiles,Sketches,Direction,false,Evidence));
            Offset+=Run.Count;
        }
        if(Recovered.Where((Group,Index)=>Group.Item2.Count(Value=>Value)!=1 || !Group.Item2[Targets[Index]]).Any())
            return new Tuple<object,bool[],bool>[0];
        return Recovered.ToArray();
    }
    Tuple<bool[],bool[],bool[],bool[]> BoundaryCapturedDirectionEvidence(IModelDoc2 Document,ISelectionMgr Selection,
        Tuple<object,Tuple<string,string,int>,Tuple<string,string,int,double,double,double>>[] Group,
        IFeature[] Profiles,ISketch[] Sketches,bool AllowRepresentative=false)
    {
        object Source=Group.Length==1?Group[0].Item1:Group.Select(Item=>Item.Item1).ToArray();
        var Evidence=BoundaryLiveSourceEvidence(Document,Source,Profiles,Sketches);
        var Specifications=Group.Select(Item=>Item.Item2).ToList();
        var Matches=Specifications.All(Item=>Item!=null)
            ?BoundaryProfileSpecificationMatches(Document,Selection,Specifications,Profiles,Sketches,false):new bool[Profiles.Length];
        var Representative=new bool[Profiles.Length];
        if(AllowRepresentative && !Evidence.Item1.Any(Value=>Value) && !Matches.Any(Value=>Value)) {
            var Candidates=new[]{BoundaryLiveSketchProfileMatches(Document,Source,Profiles,Sketches,true),
                Specifications.All(Item=>Item!=null)?BoundaryProfileSpecificationMatches(Document,Selection,Specifications,Profiles,Sketches,true):new bool[Profiles.Length],
                BoundaryLineProfileMatches(Source,Sketches,true)}.Where(Values=>Values.Any(Value=>Value)).ToArray();
            if(Candidates.Length>0) {
                Representative=Enumerable.Range(0,Profiles.Length).Select(Index=>Candidates.All(Values=>Values[Index])).ToArray();
                Check(Representative.Any(Value=>Value),"Boundary captured representative profile evidence conflicts");
            }
        }
        return Tuple.Create(Evidence.Item1,Evidence.Item2,Matches,Representative);
    }
    Tuple<object,bool[],bool> ReadCapturedBoundaryDirectionSelection(IModelDoc2 Document,ISelectionMgr Selection,
        Tuple<object,Tuple<string,string,int>,Tuple<string,string,int,double,double,double>>[] Group,
        IFeature[] Profiles,ISketch[] Sketches,int Direction,bool AllowRepresentative,Tuple<bool[],bool[],bool[],bool[]> CapturedEvidence)
    {
        var Observations=Group.Select(Item=>Tuple.Create(Item.Item1,Item.Item2)).ToArray();
        var LiveEvidence=Tuple.Create(CapturedEvidence.Item1,CapturedEvidence.Item2);
        var Specification=CapturedEvidence.Item3;
        if(Specification.Any(Value=>Value)) {
            var Matches=Specification;
            if(LiveEvidence.Item1.Any(Value=>Value))
                Matches=Matches.Select((Value,Index)=>Value && LiveEvidence.Item1[Index]).ToArray();
            if(LiveEvidence.Item2.Any(Value=>Value))
                Matches=Matches.Select((Value,Index)=>Value && LiveEvidence.Item2[Index]).ToArray();
            Check(Matches.Any(Value=>Value),"Boundary captured selection specification conflicts with live curve evidence: direction="+Direction);
            LiveEvidence=Tuple.Create(Matches,LiveEvidence.Item2);
        }
        if(!LiveEvidence.Item1.Any(Value=>Value)) {
            Tuple<bool[],bool[]> RecoveredEvidence=null;
            var Recovered=BoundaryReselectSpecifications(Document,Selection,Group.Select(Item=>Item.Item3).ToArray(),
                Source=>RecoveredEvidence=BoundaryLiveSourceEvidence(Document,Source,Profiles,Sketches));
            if(Recovered!=null) {
                var Handles=Group.Length==1?new[]{Recovered}:Array(Recovered);
                Observations=Group.Select((Item,Index)=>Tuple.Create(Handles[Index],Item.Item2)).ToArray();
                var Geometry=LiveEvidence.Item2;
                if(RecoveredEvidence.Item2.Any(Value=>Value)) {
                    if(Geometry.Any(Value=>Value)) {
                        Geometry=Geometry.Select((Value,Index)=>Value && RecoveredEvidence.Item2[Index]).ToArray();
                        Check(Geometry.Any(Value=>Value),"Boundary reselected curve geometry differs: direction="+Direction);
                    } else Geometry=RecoveredEvidence.Item2;
                }
                LiveEvidence=Tuple.Create(RecoveredEvidence.Item1,Geometry);
            } else {
                Observations=Group.Select(Item=>Tuple.Create(
                    (Item.Item1==null || BoundaryOpaqueSource(Item.Item1)
                        ?BoundaryReselectSpecifications(Document,Selection,new[]{Item.Item3}):null)??Item.Item1,Item.Item2)).ToArray();
            }
        }
        return ReadBoundaryDirectionSelection(Document,Selection,Observations,Profiles,Sketches,Direction,AllowRepresentative,LiveEvidence,Specification,CapturedEvidence.Item4);
    }
    Tuple<object,bool[],bool> ReadBoundaryDirectionSelection(IModelDoc2 Document,ISelectionMgr Selection,Tuple<object,Tuple<string,string,int>>[] Group,IFeature[] Profiles,ISketch[] Sketches,int Direction,bool AllowRepresentative,Tuple<bool[],bool[]> LiveEvidence,bool[] CapturedSpecification,bool[] CapturedRepresentative)
    {
        var Specifications=Group.Select(Item=>Item.Item2).ToList();
        bool CompleteSpecification=Specifications.All(Item=>Item!=null);
        var Specification=CapturedSpecification.Any(Value=>Value)?CapturedSpecification:CompleteSpecification
            ?BoundaryProfileSpecificationMatches(Document,Selection,Specifications,Profiles,Sketches,false):new bool[Profiles.Length];
        var RepresentativeSpecification=AllowRepresentative && CompleteSpecification && !Specification.Any(Value=>Value)
            ?BoundaryProfileSpecificationMatches(Document,Selection,Specifications,Profiles,Sketches,true):new bool[Profiles.Length];
        var Handles=Group.Select(Item=>Item.Item1).ToArray();
        object Source=Handles.Length==1?Handles[0]:Handles;
        object Resolved=Source;
        var Matches=BoundarySourceMatches(Document,Source,Profiles,Sketches,out Resolved,LiveEvidence);
        if(!Matches.Any(Value=>Value) && !Specification.Any(Value=>Value)) {
            var Recovered=Group.Select(Item=>Item.Item1==null || BoundaryOpaqueSource(Item.Item1)
                ?BoundaryNamedSelectionMember(Document,Selection,Item.Item2,Profiles,Sketches)??Item.Item1
                :Item.Item1).ToArray();
            if(Recovered.Where((Member,Index)=>!ReferenceEquals(Member,Handles[Index])).Any()) {
                object RecoveredSource=Recovered.Length==1?Recovered[0]:Recovered;
                object RecoveredResolved;
                var RecoveredMatches=BoundarySourceMatches(Document,RecoveredSource,Profiles,Sketches,out RecoveredResolved);
                if(RecoveredMatches.Any(Value=>Value)) {
                    Matches=RecoveredMatches;
                    Resolved=RecoveredResolved;
                }
            }
        }
        if(AllowRepresentative && CapturedRepresentative.Any(Value=>Value)) {
            if(Matches.Any(Value=>Value)) {
                Matches=Matches.Select((Value,Index)=>Value && CapturedRepresentative[Index]).ToArray();
                Check(Matches.Any(Value=>Value),"Boundary full profile conflicts with captured representative evidence: direction="+Direction);
            }
            if(Specification.Any(Value=>Value)) {
                Specification=Specification.Select((Value,Index)=>Value && CapturedRepresentative[Index]).ToArray();
                Check(Specification.Any(Value=>Value),"Boundary profile specification conflicts with captured representative evidence: direction="+Direction);
            }
        }
        if(Matches.Any(Value=>Value) && Specification.Any(Value=>Value)) {
            var Consistent=Matches.Select((Value,Index)=>Value && Specification[Index]).ToArray();
            Check(Consistent.Any(Value=>Value),"Boundary selection object and specification identify different profiles: direction="+Direction);
            return Tuple.Create(Resolved,Consistent,false);
        }
        if(Matches.Any(Value=>Value)) return Tuple.Create(Resolved,Matches,false);
        if(Specification.Any(Value=>Value)) return Tuple.Create(Source,Specification,false);
        if(AllowRepresentative) {
            Resolved=BoundaryRepresentativeSource(Document,Resolved);
            Matches=BoundaryRepresentativeProfileMatches(Document,Resolved,Profiles,Sketches);
            if(CapturedRepresentative.Any(Value=>Value)) {
                if(!Matches.Any(Value=>Value)) Matches=CapturedRepresentative;
                else {
                    Matches=Matches.Select((Value,Index)=>Value && CapturedRepresentative[Index]).ToArray();
                    Check(Matches.Any(Value=>Value),"Boundary representative conflicts with captured profile evidence: direction="+Direction);
                }
            }
            if(RepresentativeSpecification.Any(Value=>Value)) {
                if(!Matches.Any(Value=>Value)) Matches=RepresentativeSpecification;
                else Matches=Matches.Select((Value,Index)=>Value && RepresentativeSpecification[Index]).ToArray();
            }
            if(Matches.Any(Value=>Value)) return Tuple.Create(Resolved,Matches,true);
        }
        return Tuple.Create(Source,Specification,false);
    }
    object BoundaryNamedSelectionMember(IModelDoc2 Document,ISelectionMgr Selection,Tuple<string,string,int> Specification,IFeature[] Profiles,ISketch[] Sketches)
    {
        if(Specification==null) return null;
        if(Specification.Item3==(int)swSelectType_e.swSelSKETCHES) {
            var Matches=Profiles.Where(Profile=>BoundarySketchSpecificationMatches(Document,Specification.Item1,Specification.Item2,Specification.Item3,Profile)).ToArray();
            return Matches.Length==1?Matches[0]:null;
        }
        if(!BoundaryQualifiedSegment(Specification.Item1,Specification.Item3)) return null;
        var Candidates=new List<ISketchSegment>();
        try {
            for(int Index=0;Index<Sketches.Length;Index++) {
                foreach(var Segment in Array(Sketches[Index].GetSketchSegments()).Cast<ISketchSegment>()) {
                    if(Segment.ConstructionGeometry) continue;
                    if(BoundarySegmentNameMatches(Document,Selection,Specification.Item1,Segment,Profiles[Index])) Candidates.Add(Segment);
                }
            }
        } catch(COMException) { return null; }
        catch(InvalidComObjectException) { return null; }
        return Candidates.Count==1?Candidates[0]:null;
    }
    object[][] BoundaryCurveGroupMembers(object Source,bool Edges)
    {
        if(Source==null) return new object[0][];
        try {
            if(Source is System.Array) {
                var Groups=new[]{new object[0]};
                foreach(var Member in Array(Source)) {
                    var Alternatives=BoundaryCurveGroupMembers(Member,Edges).Where(Alternative=>Alternative.Length>0).ToArray();
                    Groups=Groups.SelectMany(Group=>Alternatives.Select(Alternative=>Group.Concat(Alternative).ToArray())).ToArray();
                }
                return Groups;
            }
            var Contour=Source as ISketchContour;
            if(Contour!=null) return new[]{Array(Edges?Contour.GetEdges():Contour.GetSketchSegments())};
            var Path=Source as ISketchPath;
            if(Path!=null && !Edges) return new[]{Array(Path.GetSketchSegments())};
            var Region=Source as ISketchRegion;
            if(Region!=null && Edges) return new[]{Array(Region.GetEdges())};
            var Face=Source as IFace2;
            if(Face!=null && Edges) {
                var Members=Array(Face.GetEdges());
                return Members.Length==Face.GetEdgeCount()?new[]{Members}:new object[0][];
            }
            var Sketch=Source as ISketch;
            var Feature=Source as IFeature;
            if(Sketch==null && Feature!=null) Sketch=Feature.GetSpecificFeature2() as ISketch;
            if(Sketch!=null) {
                var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()
                    .Where(Segment=>!Segment.ConstructionGeometry).ToArray();
                if(!Edges) return new[]{Segments.Cast<object>().ToArray()};
                var Contours=Array(Sketch.GetSketchContours()).Cast<ISketchContour>().ToArray();
                var Members=Contours.SelectMany(Item=>Array(Item.GetSketchSegments())).Cast<ISketchSegment>().ToArray();
                if(Segments.Length==0 || Members.Length!=Segments.Length
                    || !Segments.All(Segment=>Members.Count(Member=>BoundarySegmentIDMatches(Member,Segment))==1)
                    || !Members.All(Member=>Segments.Count(Segment=>BoundarySegmentIDMatches(Member,Segment))==1)) return new object[0][];
                return BoundaryContourEdgeSets(Sketch,Contours).Select(SketchEdges=>SketchEdges.Cast<object>().ToArray()).ToArray();
            }
            return new[]{new[]{Source}};
        } catch(COMException) { return new object[0][]; }
    }
    bool BoundaryMemberSetsMatch(IModelDoc2 Document,object[] Actual,object[] Members,bool AllowRepresentative=false)
    {
        if(Actual.Length==0 || Actual.Length>Members.Length || (!AllowRepresentative && Actual.Length!=Members.Length)
            || Actual.Any(Item=>Item==null) || Members.Any(Item=>Item==null)) return false;
        var Equalities=Actual.Select(Item=>Members.Select(Member=>BoundaryCurveMemberMatches(Document,Item,Member)).ToArray()).ToArray();
        return UniqueBoundaryAssignment(Equalities)!=null;
    }
    static bool[][] UniqueBoundaryAssignment(bool[][] Equalities)
    {
        var Candidates=Equalities.Select(Row=>(bool[])Row.Clone()).ToArray();
        var Result=Equalities.Select(Row=>new bool[Row.Length]).ToArray();
        var Remaining=new HashSet<int>(Enumerable.Range(0,Candidates.Length));
        while(Remaining.Count>0) {
            int Row=Remaining.Where(Index=>Candidates[Index].Count(Value=>Value)==1).DefaultIfEmpty(-1).First();
            if(Row<0) return null;
            int Target=System.Array.IndexOf(Candidates[Row],true);
            Result[Row][Target]=true;
            Remaining.Remove(Row);
            foreach(int Other in Remaining) Candidates[Other][Target]=false;
        }
        return Result;
    }
    bool BoundarySelectionGroupMatches(IModelDoc2 Document,object Source,object Selected)
    {
        var Actual=BoundarySourceMembers(Source);
        var Members=BoundarySourceMembers(Selected);
        if(BoundaryMemberSetsMatch(Document,Actual,Members)) return true;
        foreach(bool Edges in new[]{false,true}) {
            var ActualSets=BoundaryCurveGroupMembers(Source,Edges);
            var MemberSets=BoundaryCurveGroupMembers(Selected,Edges);
            if(ActualSets.Any(ActualSet=>MemberSets.Any(MemberSet=>BoundaryMemberSetsMatch(Document,ActualSet,MemberSet)))) return true;
        }
        return false;
    }
    bool BoundaryReadbackGroupMatches(IModelDoc2 Document,object Source,object Selected)
    {
        var Actual=BoundarySourceMembers(Source);
        var Expected=BoundarySourceMembers(Selected);
        if(Actual.Any(Member=>Member==null) || Expected.Any(Member=>Member==null)) return false;
        if(BoundarySelectionGroupMatches(Document,Source,Selected)) return true;
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var ResolvedSelection=Expected
            .Select(Member=>BoundarySelectedObject(Document,Member,AllowGroup:true)??Member).ToArray();
        if(BoundarySelectionGroupMatches(Document,Source,ResolvedSelection)) return true;
        object[] ReselectedMembers=null;
        if(BoundaryReadSourceSelection(Document,Selection,Source,Current=> {
            ReselectedMembers=Enumerable.Range(1,Current.GetSelectedObjectCount2(-1))
                .Select(Index=>BoundarySelectionHandle(Current,Index)).ToArray();
            return ReselectedMembers.Length>0 && ReselectedMembers.All(Member=>Member!=null);
        },()=>BoundarySelectionGroupMatches(Document,ReselectedMembers,Selected)
            || BoundarySelectionGroupMatches(Document,ReselectedMembers,ResolvedSelection))) return true;
        var ResolvedSource=Actual
            .Select(Member=>BoundarySelectedObject(Document,Member,AllowGroup:true)??Member).ToArray();
        if(BoundarySelectionGroupMatches(Document,ResolvedSource,ResolvedSelection)
            || BoundarySelectionGroupMatches(Document,ResolvedSource,Selected)) return true;
        var PersistentSource=Actual.Select(Member=>BoundaryPersistentSource(Document,Member)).ToArray();
        var PersistentSelection=Expected.Select(Member=>BoundaryPersistentSource(Document,Member)).ToArray();
        if(BoundarySelectionGroupMatches(Document,PersistentSource,PersistentSelection)) return true;
        if(Actual.Length!=Expected.Length) return false;
        var Equalities=Actual.Select((Member,Index)=>Expected.Select((Item,Target)=>
            BoundaryCurveMemberMatches(Document,Member,Item)
            || BoundarySelectionGroupMatches(Document,ResolvedSource[Index],Item)
            || BoundarySelectionGroupMatches(Document,ResolvedSource[Index],ResolvedSelection[Target])
            || BoundaryCurveMemberMatches(Document,PersistentSource[Index],PersistentSelection[Target])).ToArray()).ToArray();
        return UniqueBoundaryAssignment(Equalities)!=null;
    }
    bool BoundarySelectionRepresentativeMatches(IModelDoc2 Document,object Source,object Selected)
    {
        var Actual=BoundarySourceMembers(Source);
        if(Actual.Length==0 || Actual.Any(Item=>!(Item is ISketchSegment) && !(Item is IEdge) && !(Item is ICurve))) return false;
        foreach(bool Edges in new[]{false,true}) {
            var MemberSets=BoundaryCurveGroupMembers(Selected,Edges);
            if(MemberSets.Any(Members=>BoundaryMemberSetsMatch(Document,Actual,Members,AllowRepresentative:true))) return true;
        }
        return false;
    }
    double[][] BoundaryLineEndpoints(object Source,ISketch KnownSketch=null,bool SketchSpace=false)
    {
        try {
            double[] Start,End;
            var Segment=Source as ISketchSegment;
            if(Segment!=null) {
                var Line=Source as ISketchLine;
                if(Line==null || Segment.ConstructionGeometry) return null;
                var Sketch=KnownSketch??Segment.GetSketch();
                var First=Line.IGetStartPoint2();
                var Last=Line.IGetEndPoint2();
                if(Sketch==null || First==null || Last==null) return null;
                Start=V(First);
                End=V(Last);
                if(!Sketch.Is3D() && !SketchSpace) {
                    var TransformToSketch=Sketch.ModelToSketchTransform;
                    var Inverse=TransformToSketch==null?null:TransformToSketch.IInverse();
                    if(Inverse==null) return null;
                    Start=Transform(Start,Inverse);
                    End=Transform(End,Inverse);
                }
            } else {
                var Edge=Source as IEdge;
                var Curve=Edge==null?Source as ICurve:Edge.GetCurve() as ICurve;
                if(Curve==null) return null;
                if(Edge!=null) {
                    var Parameters=Edge.GetCurveParams3();
                    if(Parameters==null) return null;
                    if(Parameters.CurveType!=(int)swCurveTypes_e.LINE_TYPE && !BoundaryStraightCurve(Curve)) return null;
                    Start=Parameters.StartPoint as double[];
                    End=Parameters.EndPoint as double[];
                } else {
                    double Lower,Upper;
                    bool Closed,Periodic;
                    if(!BoundaryStraightCurve(Curve) || !Curve.IsTrimmedCurve()
                        || !Curve.GetEndParams(out Lower,out Upper,out Closed,out Periodic)
                        || Closed || Periodic || !CurveFinite(Lower) || !CurveFinite(Upper) || Upper<=Lower) return null;
                    Start=CheckedCurveEvaluation(Curve.Evaluate2(Lower,0),0).Take(3).ToArray();
                    End=CheckedCurveEvaluation(Curve.Evaluate2(Upper,0),0).Take(3).ToArray();
                }
            }
            if(Start==null || End==null || Start.Length!=3 || End.Length!=3
                || !Start.All(CurveFinite) || !End.All(CurveFinite) || BoundaryPointMatches(Start,End)) return null;
            return new[]{Start,End};
        } catch(COMException) { return null; }
        catch(InvalidOperationException) { return null; }
    }
    static bool BoundaryStraightCurve(ICurve Curve)
    {
        if(Curve.IsLine()) return true;
        var BaseCurve=Curve.IsTrimmedCurve()?Curve.GetBaseCurve():null;
        return BaseCurve!=null && BaseCurve.IsLine();
    }
    static bool BoundaryPointMatches(double[] Left,double[] Right)
    {
        return Enumerable.Range(0,3).All(Index=>Math.Abs(Left[Index]-Right[Index])<=1e-8);
    }
    static bool BoundaryLinesMatch(double[][] Left,double[][] Right)
    {
        return Left!=null && Right!=null
            && ((BoundaryPointMatches(Left[0],Right[0]) && BoundaryPointMatches(Left[1],Right[1]))
                || (BoundaryPointMatches(Left[0],Right[1]) && BoundaryPointMatches(Left[1],Right[0])));
    }
    double[][][] BoundaryLineGroupEndpoints(object Source)
    {
        if(Source==null) return null;
        if(Source is System.Array) {
            var Groups=Array(Source).Select(BoundaryLineGroupEndpoints).ToArray();
            return Groups.Length>0 && Groups.All(Group=>Group!=null && Group.Length>0)
                ?Groups.SelectMany(Group=>Group).ToArray():null;
        }
        var Contour=Source as ISketchContour;
        var Path=Source as ISketchPath;
        var Region=Source as ISketchRegion;
        var Face=Source as IFace2;
        object[] Members;
        int Count;
        ISketch Sketch=null;
        if(Contour!=null) {
            Members=Array(Contour.GetSketchSegments());
            Count=Contour.GetSketchSegmentsCount();
            Sketch=Contour.Sketch;
        } else if(Path!=null) {
            Members=Array(Path.GetSketchSegments());
            Count=Path.GetSketchSegmentCount();
            Sketch=Path.GetSketch();
        } else if(Region!=null) {
            Members=Array(Region.GetEdges());
            Count=Region.GetEdgesCount();
        } else if(Face!=null) {
            Members=Array(Face.GetEdges());
            Count=Face.GetEdgeCount();
        } else {
            Sketch=Source as ISketch;
            var Feature=Source as IFeature;
            if(Sketch==null && Feature!=null) Sketch=Feature.GetSpecificFeature2() as ISketch;
            if(Sketch==null) {
                var Line=BoundaryLineEndpoints(Source);
                return Line==null?null:new[]{Line};
            }
            Members=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()
                .Where(Segment=>!Segment.ConstructionGeometry).Cast<object>().ToArray();
            Count=Members.Length;
        }
        if(Count==0 || Members.Length!=Count) return null;
        var Lines=Members.Select(Member=>BoundaryLineEndpoints(Member,Sketch)).ToArray();
        return Lines.All(Line=>Line!=null)?Lines:null;
    }
    bool[] BoundaryLineProfileMatches(object Source,ISketch[] Sketches,bool AllowRepresentative)
    {
        var Matches=new bool[Sketches.Length];
        if(Source==null) return Matches;
        try {
            var Members=BoundarySourceMembers(Source);
            var Groups=Members.Select(BoundaryLineGroupEndpoints).ToArray();
            if(Groups.Any(Group=>Group==null || Group.Length==0)) return Matches;
            var Lines=Groups.SelectMany(Group=>Group).ToArray();
            if(Lines.Length==0) return Matches;
            var SketchSpaceCandidates=Groups.SelectMany((Group,Index)=>Enumerable.Repeat(
                Members[Index] is ICurve || Members[Index] is IEdge || Members[Index] is ISketchRegion,Group.Length)).ToArray();
            bool Representative=AllowRepresentative && Members.All(Member=>Member is ISketchSegment || Member is IEdge || Member is ICurve);
            for(int Index=0;Index<Sketches.Length;Index++) {
                var Sketch=Sketches[Index];
                var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()
                    .Where(Segment=>!Segment.ConstructionGeometry).ToArray();
                if(Lines.Length>Segments.Length || (!Representative && Lines.Length!=Segments.Length)) continue;
                var Expected=Segments.Select(Segment=>BoundaryLineEndpoints(Segment,Sketch)).ToArray();
                var Equalities=Lines.Select(Line=>Expected.Select(Target=>BoundaryLinesMatch(Line,Target)).ToArray()).ToArray();
                Matches[Index]=UniqueBoundaryAssignment(Equalities)!=null;
                if(!Matches[Index] && SketchSpaceCandidates.Any(Value=>Value) && !Sketch.Is3D()) {
                    var SketchExpected=Segments.Select(Segment=>BoundaryLineEndpoints(Segment,Sketch,SketchSpace:true)).ToArray();
                    var SketchEqualities=Lines.Select((Line,LineIndex)=>(SketchSpaceCandidates[LineIndex]?SketchExpected:Expected)
                        .Select(Target=>BoundaryLinesMatch(Line,Target)).ToArray()).ToArray();
                    Matches[Index]=UniqueBoundaryAssignment(SketchEqualities)!=null;
                }
            }
        } catch(COMException) { return new bool[Sketches.Length]; }
        catch(InvalidComObjectException) { return new bool[Sketches.Length]; }
        return Matches;
    }
    object BoundaryRepresentativeSource(IModelDoc2 Document,object Source)
    {
        if(Source is System.Array) return Array(Source).Select(Member=>BoundaryRepresentativeSource(Document,Member)).ToArray();
        return BoundaryOpaqueSource(Source)?BoundarySelectedObject(Document,Source,AllowGroup:true)??Source:Source;
    }
    bool[] BoundaryNativeRepresentativeMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches)
    {
        var Resolved=BoundarySourceMembers(Source);
        return Profiles.Select((Profile,Index)=> {
            var Sketch=Sketches[Index];
            try {
                if(BoundarySelectionRepresentativeMatches(Document,Resolved,Sketch)) return true;
                if(Resolved.Length==0 || Resolved.Any(Member=>!(Member is ISketchSegment))) return false;
                var Segments=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>().Where(Segment=>!Segment.ConstructionGeometry).ToArray();
                var Equalities=Resolved.Cast<ISketchSegment>().Select(Member=>Segments.Select(Segment=>
                    BoundarySegmentMatches(Document,Member,Segment,Profile,Sketch)).ToArray()).ToArray();
                return UniqueBoundaryAssignment(Equalities)!=null;
            } catch(COMException) { return false; }
            catch(InvalidComObjectException) { return false; }
        }).ToArray();
    }
    bool[] BoundaryLiveSketchOwnerMatches(IModelDoc2 Document,ISketch Owner,IFeature[] Profiles,ISketch[] Sketches)
    {
        if(Owner==null) return new bool[Profiles.Length];
        var Feature=Owner as IFeature;
        if(Feature!=null) {
            int ID=Feature.GetID();
            return Profiles.Select(Profile=>Profile.GetID()==ID).ToArray();
        }
        var Identical=Sketches.Select(Sketch=>ReferenceEquals(Owner,Sketch)).ToArray();
        if(Identical.Any(Value=>Value)) return Identical;
        var Direct=Sketches.Select(Sketch=> {
            try { return app.IsSame(Owner,Sketch)==(int)swObjectEquality.swObjectSame; }
            catch(COMException) { return false; }
            catch(InvalidComObjectException) { return false; }
        }).ToArray();
        if(Direct.Any(Value=>Value)) return Direct;
        var Left=BoundaryPersistentReference(Document,Owner);
        if(Left!=null) {
            try {
                var Resolved=ResolveBoundaryPersistentReference(Document,Left) as IFeature;
                if(Resolved!=null && Resolved.GetSpecificFeature2() is ISketch) {
                    int ID=Resolved.GetID();
                    string Type=Resolved.GetTypeName2();
                    return Profiles.Select(Profile=>Profile.GetID()==ID && Profile.GetTypeName2()==Type).ToArray();
                }
            } catch(COMException) { }
            catch(InvalidComObjectException) { }
            var Persistent=Profiles.Select((Profile,Index)=>new object[]{Profile,Sketches[Index]}.Any(Target=> {
                var Right=BoundaryPersistentReference(Document,Target);
                if(Right==null) return false;
                try { return Document.Extension.IsSamePersistentID(Left,Right)==(int)swObjectEquality.swObjectSame; }
                catch(COMException) { return false; }
                catch(InvalidComObjectException) { return false; }
            })).ToArray();
            if(Persistent.Any(Value=>Value)) return Persistent;
        }
        try {
            var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
            string Name,Type;
            int Kind;
            if(Selection.GetSelectByIdSpecification(Owner,out Name,out Type,out Kind))
                return Profiles.Select(Profile=>BoundarySketchSpecificationMatches(Document,Name,Type,Kind,Profile)).ToArray();
        } catch(COMException) { }
        catch(InvalidComObjectException) { }
        return new bool[Profiles.Length];
    }
    bool[] BoundaryLiveSketchProfileMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches,bool AllowRepresentative)
    {
        var Members=BoundarySourceMembers(Source);
        try {
            if(Members.Length==1) {
                var Feature=Members[0] as IFeature;
                if(Feature!=null) {
                    int ID=Feature.GetID();
                    return Profiles.Select(Profile=>Profile.GetID()==ID).ToArray();
                }
                var WholeSketch=Members[0] as ISketch;
                if(WholeSketch!=null) return BoundaryLiveSketchOwnerMatches(Document,WholeSketch,Profiles,Sketches);
            }
            var Selected=new List<Tuple<int,int,int>>();
            var Owners=new List<ISketch>();
            foreach(var Member in Members) {
                var Segment=Member as ISketchSegment;
                var Contour=Member as ISketchContour;
                var Path=Member as ISketchPath;
                ISketch Owner;
                object[] Segments;
                if(Segment!=null) { Owner=Segment.GetSketch(); Segments=new object[]{Segment}; }
                else if(Contour!=null) { Owner=Contour.Sketch; Segments=Array(Contour.GetSketchSegments()); }
                else if(Path!=null) { Owner=Path.GetSketch(); Segments=Array(Path.GetSketchSegments()); }
                else return new bool[Profiles.Length];
                if(Owner==null || Segments.Length==0 || Segments.Any(Item=>!(Item is ISketchSegment))) return new bool[Profiles.Length];
                foreach(var Item in Segments.Cast<ISketchSegment>()) {
                    if(Item.ConstructionGeometry) return new bool[Profiles.Length];
                    var Identity=BoundarySegmentIdentity(Item);
                    if(Identity==null) return new bool[Profiles.Length];
                    Selected.Add(Identity);
                }
                Owners.Add(Owner);
            }
            if(Selected.Count==0) return new bool[Profiles.Length];
            var SegmentMatches=Sketches.Select(Sketch=> {
                try {
                    var Expected=Array(Sketch.GetSketchSegments()).Cast<ISketchSegment>()
                        .Where(Segment=>!Segment.ConstructionGeometry).Select(BoundarySegmentIdentity).ToArray();
                    if(Selected.Count>Expected.Length || (!AllowRepresentative && Selected.Count!=Expected.Length)) return false;
                    return UniqueBoundaryAssignment(Selected.Select(Identity=>Expected.Select(Target=>Identity.Equals(Target)).ToArray()).ToArray())!=null;
                } catch(COMException) { return false; }
                catch(InvalidComObjectException) { return false; }
            }).ToArray();
            if(!SegmentMatches.Any(Value=>Value)) return SegmentMatches;
            var OwnerMatches=Owners.Distinct().Select(Owner=>BoundaryLiveSketchOwnerMatches(Document,Owner,Profiles,Sketches)).ToArray();
            return SegmentMatches.Select((Match,Index)=>Match && OwnerMatches.All(Values=>Values[Index])).ToArray();
        } catch(COMException) { return new bool[Profiles.Length]; }
        catch(InvalidComObjectException) { return new bool[Profiles.Length]; }
    }
    bool[] BoundaryRepresentativeProfileMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches)
    {
        var Matches=BoundaryNativeRepresentativeMatches(Document,Source,Profiles,Sketches);
        if(Matches.Any(Value=>Value)) return Matches;
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
        var SpecificationMatches=BoundarySourceSpecificationMatches(Document,Selection,Source,Profiles,Sketches,AllowRepresentative:true);
        if(SpecificationMatches.Any(Value=>Value)) return SpecificationMatches;
        object SelectedSource=null;
        bool[] SelectedGeometry=null;
        if(BoundaryReadSourceSelection(Document,Selection,Source,Current=> {
            int Count=Current.GetSelectedObjectCount2(-1);
            Matches=BoundarySelectionSpecification(Document,Current,Enumerable.Range(1,Count).ToArray(),Profiles,Sketches,AllowRepresentative:true);
            if(Matches.Any(Value=>Value)) return true;
            var Members=Enumerable.Range(1,Count).Select(Index=>BoundarySelectionHandle(Current,Index)).ToArray();
            if(Members.Length==0 || Members.SelectMany(BoundarySourceMembers).Any(Member=>Member==null)) return false;
            SelectedSource=Members.Length==1?Members[0]:Members;
            Matches=BoundaryLiveSketchProfileMatches(Document,SelectedSource,Profiles,Sketches,true);
            if(Matches.Any(Value=>Value)) return true;
            SelectedGeometry=BoundaryLineProfileMatches(SelectedSource,Sketches,true);
            return true;
        },()=> {
            if(Matches.Any(Value=>Value)) return true;
            Matches=BoundaryNativeProfileMatches(Document,SelectedSource,Profiles,Sketches);
            if(!Matches.Any(Value=>Value))
                Matches=BoundaryNativeRepresentativeMatches(Document,SelectedSource,Profiles,Sketches);
            if(SelectedGeometry.Any(Value=>Value))
                Matches=Matches.Any(Value=>Value)?Matches.Select((Value,Index)=>Value && SelectedGeometry[Index]).ToArray():SelectedGeometry;
            return Matches.Any(Value=>Value);
        })) return Matches;
        return BoundaryLineProfileMatches(Source,Sketches,true);
    }
    static bool BoundaryOpaqueSource(object Source)
    {
        if(Source is System.Array) {
            var Members=Array(Source);
            return Members.Length>0 && Members.All(BoundaryOpaqueSource);
        }
        return Source!=null && !(Source is IFeature) && !(Source is ISketch)
            && !(Source is ISketchContour) && !(Source is ISketchRegion) && !(Source is ISketchSegment)
            && !(Source is ISketchPath) && !(Source is IEdge) && !(Source is ICurve) && !(Source is IFace2);
    }
    object BoundaryPersistentSource(IModelDoc2 Document,object Source)
    {
        if(Source is System.Array) {
            var Members=Array(Source);
            var Resolved=Members.Select(Member=>BoundaryPersistentSource(Document,Member)).ToArray();
            return Members.Where((Member,Index)=>!ReferenceEquals(Member,Resolved[Index])).Any()?Resolved:Source;
        }
        var ResolvedSource=BoundaryPersistentObject(Document,Source);
        if(!BoundaryOpaqueSource(Source) && (BoundaryOpaqueSource(ResolvedSource)
            || (!(Source is ISketch) && !(Source is IFeature) && (ResolvedSource is IFeature || ResolvedSource is ISketch)))) return Source;
        return ResolvedSource??Source;
    }
    bool[] BoundaryNativeProfileMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches)
    {
        return Profiles.Select((Profile,Target)=> {
            try { return BoundaryProfileMatches(Document,Source,Profile,Sketches[Target]); }
            catch(COMException) { return false; }
            catch(InvalidComObjectException) { return false; }
        }).ToArray();
    }
    bool[] BoundaryMatchingDirectionGroups(IModelDoc2 Document,object Source,Tuple<object,bool[],bool>[] Selections)
    {
        var Exact=Selections.Select(Item=>BoundaryReadbackGroupMatches(Document,Source,Item.Item1)).ToArray();
        if(Exact.Any(Value=>Value)) return Exact;
        return Selections.Select(Item=>BoundarySelectionRepresentativeMatches(Document,Source,Item.Item1)).ToArray();
    }
    bool[] BoundaryCorroboratedProfileMatches(IModelDoc2 Document,object Source,bool[] Matches,IFeature[] Profiles,ISketch[] Sketches,Tuple<object,bool[],bool>[] Selections,int Index,bool AllowOpaque=false)
    {
        var Selected=Index<Selections.Length?Selections[Index]:null;
        if(Matches.Count(Value=>Value)>1 && Selected!=null && Selected.Item2.Count(Value=>Value)==1) {
            var Groups=BoundaryMatchingDirectionGroups(Document,Source,Selections);
            if(Groups.Any(Value=>Value) && !Groups[Index])
                return new bool[Profiles.Length];
        }
        if(!Matches.Any(Value=>Value)) {
            var Representative=BoundaryRepresentativeSource(Document,Source);
            bool AmbiguousGroup=false;
            if(Selected!=null) {
                var Groups=BoundaryMatchingDirectionGroups(Document,Representative,Selections);
                if(Groups.Any(Value=>Value)) {
                    if(!Groups[Index])
                        return new bool[Profiles.Length];
                    AmbiguousGroup=Groups.Count(Value=>Value)>1;
                    if(!AmbiguousGroup && Selected.Item2.Count(Value=>Value)==1)
                        return Selected.Item2;
                }
            }
            Matches=BoundaryRepresentativeProfileMatches(Document,Representative,Profiles,Sketches);
            if(AllowOpaque && !AmbiguousGroup && !Matches.Any(Value=>Value) && Selected!=null && !Selected.Item3
                && Selected.Item2.Count(Value=>Value)==1) {
                var Members=BoundarySourceMembers(Representative);
                if(Members.Any(BoundaryOpaqueSource)) {
                    var Available=Members.Select(Member=>BoundaryOpaqueSource(Member)?null:Member).ToArray();
                    Matches=BoundaryIncompleteProfileMatches(Document,Available,Profiles,Sketches,Selected);
                }
            }
        }
        if(Selected!=null && Selected.Item2.Any(Value=>Value))
            return Matches.Select((Value,Target)=>Value && Selected.Item2[Target]).ToArray();
        return Matches;
    }
    Tuple<bool[],bool[]> BoundaryLiveSourceEvidence(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches)
    {
        var Identity=BoundaryLiveSketchProfileMatches(Document,Source,Profiles,Sketches,false);
        if(!Identity.Any(Value=>Value)) {
            try {
                var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager);
                Identity=BoundarySourceSpecificationMatches(Document,Selection,Source,Profiles,Sketches);
            } catch(COMException) { }
            catch(InvalidComObjectException) { }
        }
        return Tuple.Create(Identity,BoundaryLineProfileMatches(Source,Sketches,false));
    }
    bool[] BoundarySourceMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches,out object Resolved,Tuple<bool[],bool[]> LiveEvidence=null)
    {
        Resolved=Source;
        var Evidence=LiveEvidence??BoundaryLiveSourceEvidence(Document,Source,Profiles,Sketches);
        var Matches=Evidence.Item1;
        var OriginalGeometry=Evidence.Item2;
        if(!Matches.Any(Value=>Value)) Matches=BoundaryNativeProfileMatches(Document,Source,Profiles,Sketches);
        if(Source!=null && !Matches.Any(Value=>Value))
            Matches=BoundaryReselectedProfileMatches(Document,Source,Profiles,Sketches);
        if(Source!=null && !Matches.Any(Value=>Value)) {
            Resolved=BoundaryPersistentSource(Document,Source);
            if(!ReferenceEquals(Resolved,Source)) {
                Matches=BoundaryNativeProfileMatches(Document,Resolved,Profiles,Sketches);
                if(!Matches.Any(Value=>Value))
                    Matches=BoundaryReselectedProfileMatches(Document,Resolved,Profiles,Sketches);
            }
        }
        if(!Matches.Any(Value=>Value)) {
            Matches=ReferenceEquals(Resolved,Source)?OriginalGeometry:BoundaryLineProfileMatches(Resolved,Sketches,false);
            if(OriginalGeometry.Any(Value=>Value)) {
                if(!Matches.Any(Value=>Value)) Matches=OriginalGeometry;
                else Matches=Matches.Select((Value,Index)=>Value && OriginalGeometry[Index]).ToArray();
            }
        }
        if(Matches.Any(Value=>Value)) {
            var Geometry=OriginalGeometry;
            if(!Geometry.Any(Value=>Value) && !ReferenceEquals(Resolved,Source))
                Geometry=BoundaryLineProfileMatches(Resolved,Sketches,false);
            if(Geometry.Any(Value=>Value))
                Matches=Matches.Select((Value,Index)=>Value && Geometry[Index]).ToArray();
            if(Matches.Count(Value=>Value)>1) {
                var Reselected=BoundaryReselectedProfileMatches(Document,Resolved,Profiles,Sketches);
                if(Reselected.Any(Value=>Value))
                    Matches=Matches.Select((Value,Index)=>Value && Reselected[Index]).ToArray();
            }
        }
        return Matches;
    }
    bool[] BoundaryIncompleteProfileMatches(IModelDoc2 Document,object Source,IFeature[] Profiles,ISketch[] Sketches,Tuple<object,bool[],bool> Selected)
    {
        if(Selected==null || Selected.Item3 || !Selected.Item2.Any(Value=>Value))
            return new bool[Profiles.Length];
        var Members=BoundarySourceMembers(Source).Where(Member=>Member!=null).ToArray();
        if(Members.Length==0)
            return Selected.Item2.Count(Value=>Value)==1?Selected.Item2:new bool[Profiles.Length];
        object Present=Members.Length==1?Members[0]:Members;
        object Resolved;
        var Matches=BoundarySourceMatches(Document,Present,Profiles,Sketches,out Resolved);
        if(!Matches.Any(Value=>Value))
            Matches=BoundaryRepresentativeProfileMatches(Document,Resolved,Profiles,Sketches);
        if(!Matches.Any(Value=>Value) && BoundarySourceMembers(Resolved).Any(BoundaryOpaqueSource)) {
            var Available=BoundarySourceMembers(BoundaryRepresentativeSource(Document,Resolved))
                .Where(Member=>Member!=null && !BoundaryOpaqueSource(Member)).ToArray();
            if(Available.Length==0)
                return Selected.Item2.Count(Value=>Value)==1?Selected.Item2:new bool[Profiles.Length];
            Present=Available.Length==1?Available[0]:Available;
            Matches=BoundarySourceMatches(Document,Present,Profiles,Sketches,out Resolved);
            if(!Matches.Any(Value=>Value))
                Matches=BoundaryRepresentativeProfileMatches(Document,Resolved,Profiles,Sketches);
        }
        return Matches.Select((Value,Target)=>Value && Selected.Item2[Target]).ToArray();
    }
    int[][] BoundaryProfileEqualities(IModelDoc2 Document,object[] Sources,IFeature[] Profiles,ISketch[] Sketches,int Direction,
        Func<Tuple<object,bool[],bool>[]> ResolveSelections)
    {
        var Equalities=new List<bool[]>();
        var ResolvedSources=(object[])Sources.Clone();
        var Incomplete=Sources.Select(Source=>BoundarySourceMembers(Source).Any(Member=>Member==null)).ToArray();
        var LiveEvidence=Sources.Select((Source,Index)=>Incomplete[Index]?null:
            BoundaryLiveSourceEvidence(Document,Source,Profiles,Sketches)).ToArray();
        var LiveEqualities=LiveEvidence.Select(Evidence=> {
            if(Evidence==null) return new bool[Profiles.Length];
            bool HasGeometry=Evidence.Item2.Any(Value=>Value);
            return Evidence.Item1.Select((Value,Target)=>Value && (!HasGeometry || Evidence.Item2[Target])).ToArray();
        }).ToArray();
        var Result=UniqueBoundaryAssignment(LiveEqualities);
        if(Result!=null)
            return Result.Select(Values=>Values.Select(Value=>Value?(int)swObjectEquality.swObjectSame:(int)swObjectEquality.swObjectNotSame).ToArray()).ToArray();
        for(int Index=0;Index<Sources.Length;Index++) {
            Equalities.Add(Incomplete[Index]?new bool[Profiles.Length]:
                BoundarySourceMatches(Document,Sources[Index],Profiles,Sketches,out ResolvedSources[Index],LiveEvidence[Index]));
        }
        if(UniqueBoundaryAssignment(Equalities.ToArray())==null) {
            var Selections=ResolveSelections();
            bool MissingSources=Incomplete.Any(Value=>Value);
            if(MissingSources) {
                Check(Selections.Length==Sources.Length,"Missing boundary curve handles without a complete native direction selection: direction="+Direction);
                for(int Index=0;Index<Sources.Length;Index++) {
                    if(!Incomplete[Index]) continue;
                    var Matches=BoundaryIncompleteProfileMatches(Document,Sources[Index],Profiles,Sketches,Selections[Index]);
                    Equalities[Index]=Matches;
                }
            }
            if(Selections.Length==0 || Selections.Length==Sources.Length) {
                bool AllowOpaque=Selections.Length==Sources.Length && Selections.All(Item=>Item.Item2.Count(Value=>Value)==1);
                var Representatives=Equalities.Select((Values,Index)=>Incomplete[Index]?Values:
                    BoundaryCorroboratedProfileMatches(Document,ResolvedSources[Index],Values,Profiles,Sketches,Selections,Index,AllowOpaque)).ToArray();
                var Assignment=UniqueBoundaryAssignment(Representatives);
                if(Assignment!=null) Equalities=Assignment.ToList();
                else if((!MissingSources && Selections.Length==0
                    && Sources.Any(Source=>Source is System.Array))
                    || (Selections.Length==Sources.Length
                        && Selections.All(Item=>!Item.Item3 && Item.Item2.Count(Value=>Value)==1)
                        && UniqueBoundaryAssignment(Selections.Select(Item=>Item.Item2).ToArray())!=null)) {
                    return BoundaryPartitionSources(Document,Sources,Sources.Length,Profiles,Sketches,Direction,
                        "curve entries do not identify distinct profiles: direction="+Direction
                        +"; source_group_sizes="+Json.Serialize(Sources.Select(Source=>BoundarySourceMembers(Source).Length).ToArray())
                        +"; direction_selection_groups="+Selections.Length,Selections);
                } else {
                    Check(!MissingSources,
                        "Boundary curve handles and native direction selections do not identify distinct profiles: direction="+Direction);
                    Equalities=Representatives.ToList();
                }
            }
        }
        Result=UniqueBoundaryAssignment(Equalities.ToArray());
        Check(Result!=null,
            "Boundary curves do not identify distinct profiles: direction="+Direction+" matches="+Json.Serialize(Equalities));
        return Result.Select(Values=>Values.Select(Value=>Value?(int)swObjectEquality.swObjectSame:(int)swObjectEquality.swObjectNotSame).ToArray()).ToArray();
    }
    IFeature InsertSolidBoundary(IModelDoc2 Document,IFeature First,IFeature Second,bool Cut,string Name)
    {
        short Type=(short)(Cut?3:0);
        string Call=(Cut?"cut; global influence":"base; global influence")+"; profiles="+First.Name+", "+Second.Name;
        return InsertBoundary(Document,Type,new[]{new[]{First,Second},new IFeature[0]},Name,Call);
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
        if(Boundary) Created=InsertSolidBoundary(Document,First,Second,Cut,TextValue(MapValue(Program["operation"]),"feature_name"));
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
            return Row("name",Feature.Name,"type",Feature.GetTypeName2(),"suppressed",Feature.IsSuppressed(),"error_code",Error,"warning",Error!=0 && Warning,
                "parents",Array(Feature.GetParents()).Cast<IFeature>().Select(Parent=>Parent.Name).ToArray()); }).ToArray();
        var Profiles=new[]{Tree.Single(Feature=>Feature.Name=="LoftProfileA"),Tree.Single(Feature=>Feature.Name=="LoftProfileB")};
        Reading["loft_profiles"]=Profiles.Select(Profile=> { var Sketch=NativeCast<ISketch>(Profile.GetSpecificFeature2());
            return Row("fully_defined",Sketch.GetConstrainedStatus()==3,"segments",Array(Sketch.GetSketchSegments()).Select(RelationEntity).ToArray()); }).ToArray();
        if(Boundary) {
            var ProfileIdentities=CaptureBoundaryProfileIdentities(Document,Profiles);
            var Owner=Tree.Single(Feature=>Feature.Name=="LoftFeature");
            var Attempts=new List<string>();
            var Data=BoundaryDefinition(Document,ref Owner,"Measure boundary profiles",AllowUnavailable:true,Diagnostics:Attempts);
            if(Data==null) {
                Reading["loft_controls"]=Row("definition_available",false,"definition_attempts",Attempts.ToArray());
                return Reading;
            }
            Reading["boundary_profile_dependencies"]=MeasureBoundaryProfileDependencies(Document,Owner,ProfileIdentities,Attempts);
            Document.ClearSelection2(true);
            Check(Data.AccessSelections(Document,null),"Access boundary profiles");
            try {
                int Count=Data.GetCurvesCount(0), SecondCount=Data.GetCurvesCount(1);
                bool Thin=Data.IsThinFeature();
                var Tangencies=Enumerable.Range(0,Count).Select(Index=>Data.GetGuideTangencyType(0,Index)).ToArray();
                var Equalities=BoundaryDirectionEqualities(Document,Data,0,ProfileIdentities);
                Reading["loft_controls"]=Row("profile_count",Count,"second_direction_count",SecondCount,
                    "source_equalities",Equalities,"thin",Thin,"tangencies",Tangencies);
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
