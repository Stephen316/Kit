// SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
// SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
//
// This SPDX license identifier and copyright notice must not be
// removed, altered, or obscured. Doing so is a material breach of
// the PolyForm Strict License 1.0.0 and voids all licenses granted
// to you under it immediately and permanently.

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    string AssemblyDependency(string ConfigurationPath, Dictionary<string,object> Parameters, string Parameter)
    {
        CheckPrerequisites(ConfigurationPath);
        var Configuration=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(ConfigurationPath));
        var Value=MapValue(MapValue(Parameters[Parameter])["value"]);
        var Entries=Array(Configuration["prerequisites"]).Cast<Dictionary<string,object>>().Where(Entry=>
            new[]{"recipe","case","role","kind"}.All(Key=>TextValue(Entry,Key)==TextValue(Value,Key))).ToArray();
        Check(Entries.Length==1 && TextValue(Value,"role")=="component" && TextValue(Value,"kind")=="part", "Assembly component does not resolve uniquely to a pinned part");
        return PinnedInputPath(ConfigurationPath,TextValue(Entries[0],"file"));
    }

    void ActivateAssembly(IModelDoc2 Document)
    {
        int Error=0;
        var Activated=NativeAs<IModelDoc2>(app.ActivateDoc3(Document.GetTitle(),false,0,ref Error));
        Check(Activated!=null && Error==0 && Activated.GetTitle()==Document.GetTitle(),"Activate owned assembly");
    }

    IModelDoc2 BuildAssembly(string ConfigurationPath, Dictionary<string,object> Parameters)
    {
        string First=AssemblyDependency(ConfigurationPath,Parameters,"first_component"), Second=AssemblyDependency(ConfigurationPath,Parameters,"second_component");
        Check(!String.Equals(First,Second,StringComparison.OrdinalIgnoreCase),"Assembly requires distinct component files");
        string Template=app.GetDocumentTemplate(2,"",0,0,0);
        Check(!String.IsNullOrEmpty(Template),"Missing assembly template");
        var Document=NativeAs<IModelDoc2>(app.INewDocument2(Template,0,0,0));
        Check(Document!=null && Document.GetType()==2,"Create assembly document");
        try {
            AddAssemblyComponent(Document,ConfigurationPath,First,0);
            bool Concentric=TextValue(configuredCase,"recipe")=="assembly-concentric-face-qualification";
            AddAssemblyComponent(Document,ConfigurationPath,Second,Concentric?0:NumberValue(Parameters,"offset_mm"));
            if(Concentric) MoveAssemblyComponent(Document,ConfigurationPath,Second,NumberValue(Parameters,"offset_mm"));
            Rebuild(Document);
            if(Parameters.ContainsKey("fixed")) {
                SetAssemblyFixed(Document,First,false);
                MoveAssemblyComponent(Document,ConfigurationPath,First,0);
                SetAssemblyFixed(Document,First,true);
                SetAssemblyFixed(Document,Second,false);
                AssemblyOffset(Document,ConfigurationPath,Parameters,NumberValue(Parameters,"offset_mm"));
                SetAssemblyFixed(Document,Second,AssemblyFixedValue(Parameters));
            }
            if(TextValue(configuredCase,"recipe")=="assembly-parallel-face-qualification")
                AssemblyParallelFaces(Document,ConfigurationPath,Parameters);
            if(TextValue(configuredCase,"recipe")=="assembly-coincident-face-qualification")
                AssemblyCoincidentFaces(Document,ConfigurationPath,Parameters);
            if(Concentric) AssemblyConcentricFaces(Document,ConfigurationPath,Parameters);
            if(TextValue(configuredCase,"recipe")=="assembly-perpendicular-face-qualification")
                AssemblyPerpendicularFaces(Document,ConfigurationPath,Parameters);
            AssemblyMeasure(Document,ConfigurationPath,Parameters,"as built");
            return Document;
        } catch(Exception Failure) { CloseAfterFailure(Document,Failure); throw; }
    }

    static bool AssemblyFixedValue(Dictionary<string,object> Parameters)
    {
        var Field=MapValue(Parameters["fixed"]);
        Check(TextValue(Field,"type")=="boolean" && Field["value"] is bool,"Invalid fixed state");
        return (bool)Field["value"];
    }

    void SetAssemblyFixed(IModelDoc2 Document,string PathValue,bool Fixed)
    {
        var Component=AssemblyComponent(Document,PathValue);
        if(Component.IsFixed()==Fixed) return;
        var Assembly=NativeCast<IAssemblyDoc>(Document);
        Document.ClearSelection2(true);
        try {
            Check(Component.Select4(false,null,false),"Select component state owner");
            if(Fixed) Assembly.FixComponent(); else Assembly.UnfixComponent();
        } finally { Document.ClearSelection2(true); }
        Rebuild(Document);
        Check(AssemblyComponent(Document,PathValue).IsFixed()==Fixed,"Component state change failed");
    }

    void AddAssemblyComponent(IModelDoc2 Document,string ConfigurationPath,string PathValue,double Offset)
    {
        CheckPrerequisites(ConfigurationPath);
        bool Opened;
        var Part=AssemblyPart(PathValue,out Opened);
        try {
            ActivateAssembly(Document);
            var Component=NativeCast<IAssemblyDoc>(Document).AddComponent5(PathValue,0,"",false,"",Offset*.001,0,0);
            Check(Component!=null,"Insert assembly component");
            CheckPrerequisites(ConfigurationPath);
        } finally { if(Opened) app.CloseDoc(Part.GetTitle()); }
    }

    IModelDoc2 AssemblyPart(string PathValue,out bool Opened)
    {
        var Existing=NativeAs<IModelDoc2>(app.GetOpenDocumentByName(PathValue));
        Opened=Existing==null;
        if(Existing!=null) return Existing;
        object Status;
        return Open(PathValue,out Status,true);
    }

    IComponent2 AssemblyComponent(IModelDoc2 Document,string PathValue)
    {
        var Components=Array(NativeCast<IAssemblyDoc>(Document).GetComponents(true)).Cast<IComponent2>().Where(Component=>
            String.Equals(Path.GetFullPath(Component.GetPathName()),Path.GetFullPath(PathValue),StringComparison.OrdinalIgnoreCase)).ToArray();
        Check(Components.Length==1,"Assembly component path is not unique");
        return Components[0];
    }

    Dictionary<string,object> AssemblyMeasure(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters,string Label)
    {
        Check(Document.GetType()==2,"Expected assembly document");
        CheckPrerequisites(ConfigurationPath);
        var Components=Array(NativeCast<IAssemblyDoc>(Document).GetComponents(true)).Cast<IComponent2>().ToArray();
        Check(Components.Length==2,"Assembly must contain exactly two components");
        var Rows=new List<object>();
        foreach(string Name in new[]{"first_component","second_component"}) {
            string Expected=AssemblyDependency(ConfigurationPath,Parameters,Name);
            var Component=AssemblyComponent(Document,Expected);
            var Transform=Component.Transform2;
            Check(Transform!=null,"Assembly component has no measured transform");
            double[] Data=Array(Transform.ArrayData).Select(Convert.ToDouble).ToArray();
            Check(Data.Length>=16 && Data.All(Value=>!Double.IsNaN(Value) && !Double.IsInfinity(Value)),"Invalid measured assembly transform");
            double[] Position={Data[9]*1000,Data[10]*1000,Data[11]*1000};
            bool Concentric=TextValue(configuredCase,"recipe")=="assembly-concentric-face-qualification";
            double ExpectedX=Name=="first_component"?0:Concentric?-10:NumberValue(Parameters,"offset_mm");
            double ExpectedZ=Name=="second_component"?(Concentric?NumberValue(Parameters,"offset_mm"):TextValue(configuredCase,"recipe")=="assembly-coincident-face-qualification"?5:0):0;
            Check(Math.Abs(Position[0]-ExpectedX)<1e-5 && Math.Abs(Position[1])<1e-5 && Math.Abs(Position[2]-ExpectedZ)<1e-5,"Assembly component position differs");
            if(TextValue(configuredCase,"recipe")=="assembly-perpendicular-face-qualification")
                Check(Component.IsFixed()==(Name=="first_component"),"perpendicular fixture must keep the second component movable");
            var ComponentRow=Row("parameter",Name,"sha256",Hash(Expected),"position_mm",Position,
                "configuration",Component.ReferencedConfiguration,"rotation",Data.Take(9).ToArray(),"scale",Data[12]);
            if(Parameters.ContainsKey("fixed")) {
                bool Fixed=Component.IsFixed();
                Check(Fixed==(Name=="first_component" || AssemblyFixedValue(Parameters)),"Unexpected assembly component state");
                ComponentRow["fixed"]=Fixed;
            }
            Rows.Add(ComponentRow);
        }
        CheckPrerequisites(ConfigurationPath);
        return Row("label",Label,"document_kind","assembly","components",Rows);
    }

    void AssemblyOffset(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters,double Offset)
    {
        MoveAssemblyComponent(Document,ConfigurationPath,AssemblyDependency(ConfigurationPath,Parameters,"second_component"),Offset);
    }

    void MoveAssemblyComponent(IModelDoc2 Document,string ConfigurationPath,string PathValue,double Offset)
    {
        var Component=AssemblyComponent(Document,PathValue);
        var Transform=Component.Transform2;
        Check(Transform!=null,"Missing assembly component transform");
        double[] Data=Array(Transform.ArrayData).Select(Convert.ToDouble).ToArray();
        Check(Data.Length>=16,"Invalid assembly component transform");
        if(TextValue(configuredCase,"recipe")=="assembly-concentric-face-qualification") Data[11]=Offset*.001;
        else { Data[9]=Offset*.001; Data[10]=0;
            if(TextValue(configuredCase,"recipe")!="assembly-coincident-face-qualification") Data[11]=0; }
        var Changed=NativeAs<MathTransform>(math.CreateTransform(Data));
        Check(Changed!=null && Component.SetTransformAndSolve3(Changed,false),"Change assembly component offset");
        Rebuild(Document);
        CheckPrerequisites(ConfigurationPath);
    }

    void AssemblyReplace(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Before,Dictionary<string,object> After)
    {
        string Old=AssemblyDependency(ConfigurationPath,Before,"first_component"), New=AssemblyDependency(ConfigurationPath,After,"first_component");
        Check(!String.Equals(Old,New,StringComparison.OrdinalIgnoreCase),"Assembly replacement must change the component");
        var Component=AssemblyComponent(Document,Old);
        bool Opened;
        var Part=AssemblyPart(New,out Opened);
        try {
            ActivateAssembly(Document);
            Document.ClearSelection2(true);
            Check(Component.Select4(false,null,false),"Select component to replace");
            Check(NativeCast<IAssemblyDoc>(Document).ReplaceComponents2(New,"",false,0,true),"Replace assembly component");
            Document.ClearSelection2(true);
            Rebuild(Document);
            CheckPrerequisites(ConfigurationPath);
        } finally { if(Opened) app.CloseDoc(Part.GetTitle()); }
    }
}
