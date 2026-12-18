// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    object AssemblyMateEndpoint(IModelDoc2 Document, IMateEntity2 Endpoint, int Index, string[] Inputs)
    {
        try {
            if(Endpoint==null) return Row("index",Index,"status","held","reason","missing mate entity");
            var Component=Endpoint.ReferenceComponent as IComponent2;
            var Reference=Endpoint.Reference;
            if(Component==null || Reference==null)
                return Row("index",Index,"status","held","reference_type",Endpoint.ReferenceType2,"reason","missing component or reference");
            string PathValue=Component.GetPathName();
            if(String.IsNullOrEmpty(PathValue)) return Row("index",Index,"status","held","reason","component source missing");
            string PathFull=Path.GetFullPath(PathValue);
            if(Inputs.Count(Input=>String.Equals(Input,PathFull,StringComparison.OrdinalIgnoreCase))!=1)
                return Row("index",Index,"status","held","reason","component outside pinned prerequisites");
            var Face=Reference as IFace2;
            var Owner=Face==null?null:Face.GetFeature() as IFeature;
            if(Face==null || Owner==null)
                return Row("index",Index,"status","held","reference_type",Endpoint.ReferenceType2,"reason","reference is not an owned face");
            bool Fixture=new[]{"assembly-parallel-face-qualification","assembly-coincident-face-qualification"}.Contains(TextValue(configuredCase,"recipe"));
            bool Perpendicular=TextValue(configuredCase,"recipe")=="assembly-perpendicular-face-qualification";
            bool Cylindrical=TextValue(configuredCase,"recipe")=="assembly-concentric-face-qualification";
            if(Cylindrical && app.IsSame(Face,AssemblyUniqueCylinder(Component))!=1)
                return Row("index",Index,"status","held","reason","selected face differs from fixture cylinder");
            var Surface=Face.GetSurface() as ISurface;
            object Cylinder=Cylindrical && Surface!=null && Surface.IsCylinder()?Surface.CylinderParams:null;
            bool First=Perpendicular && String.Equals(PathFull,Inputs[0],StringComparison.OrdinalIgnoreCase);
            if(Perpendicular && app.IsSame(Face,AssemblyPositiveFace(Component,First?2:1))!=1)
                return Row("index",Index,"status","held","reason","selected face differs from fixture face");
            if(Fixture && app.IsSame(Face,AssemblyPositiveCap(Component))!=1)
                return Row("index",Index,"status","held","reason","selected face differs from fixture cap");
            return Row("index",Index,"status","observed","fixture_expected_cap",Fixture,"fixture_expected_cylinder",Cylindrical,"fixture_expected_perpendicular_face",Perpendicular,
                "face_normal",Perpendicular?Face.Normal:null,"cylinder_params_m",Cylinder,"reference_type",Endpoint.ReferenceType2,
                "component_id",Component.GetID(),"component_name",Component.Name2,
                "component_source_sha256",Hash(PathFull),"configuration",Component.ReferencedConfiguration,
                "component_reference",IdentityRef(Document,Component),"face_reference",IdentityRef(Document,Face),
                "face_numeric_identity",FaceNumericIdentity(Face),"face_area_m2",Face.GetArea(),"face_box_m",Face.GetBox(),
                "feature_name",Owner.Name,"feature_type",Owner.GetTypeName2(),
                "feature_reference",IdentityRef(Document,Owner),"identity_scope","assembly_document_capture",
                "archive_face_correspondence","not_established");
        } catch(COMException) { return Row("index",Index,"status","held","reason","native endpoint query failed"); }
        catch(InvalidOperationException) { return Row("index",Index,"status","held","reason","native endpoint query failed"); }
    }

    object AssemblyMateIdentity(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters)
    {
        CheckPrerequisites(ConfigurationPath);
        object Result;
        try { Result=AssemblyMateIdentityRead(Document,ConfigurationPath,Parameters); }
        catch(COMException) { Result=Row("status","held","reason","native mate traversal failed","native_to_archive_correspondence","not_established"); }
        catch(InvalidOperationException) { Result=Row("status","held","reason","native mate traversal failed","native_to_archive_correspondence","not_established"); }
        CheckPrerequisites(ConfigurationPath);
        return Result;
    }

    object AssemblyMateIdentityRead(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters)
    {
            Check(Document.GetType()==2,"Expected assembly document");
            CheckPrerequisites(ConfigurationPath);
            string[] Inputs={AssemblyDependency(ConfigurationPath,Parameters,"first_component"),AssemblyDependency(ConfigurationPath,Parameters,"second_component")};
            Inputs=Inputs.Select(Path.GetFullPath).ToArray();
            var Seen=new List<IFeature>(); var Pending=new Stack<IFeature>(); var Mates=new List<object>();
            var First=Document.FirstFeature() as IFeature; if(First!=null) Pending.Push(First);
            while(Pending.Count>0) {
                var Feature=Pending.Pop();
                if(Seen.Any(Existing=>app.IsSame(Feature,Existing)==1)) continue;
                Check(Seen.Count<10000,"assembly feature traversal limit"); Seen.Add(Feature);
                var Next=Feature.GetNextFeature() as IFeature; if(Next!=null) Pending.Push(Next);
                var Child=Feature.GetFirstSubFeature() as IFeature;
                var Siblings=new List<IFeature>();
                while(Child!=null) {
                    Check(Siblings.Count<10000 && !Siblings.Any(Existing=>app.IsSame(Child,Existing)==1),"assembly sibling cycle");
                    Siblings.Add(Child); Pending.Push(Child); Child=Child.GetNextSubFeature() as IFeature;
                }
                string Type=Feature.GetTypeName2();
                if(Type==null || !Type.StartsWith("Mate",StringComparison.Ordinal) || Type=="MateGroup") continue;
                var Mate=Feature.GetSpecificFeature2() as IMate2;
                if(Mate==null) { Mates.Add(Row("status","held","feature_name",Feature.Name,"feature_type",Type,"reason","mate interface unavailable")); continue; }
                int Count=Mate.GetMateEntityCount(); Check(Count>=0 && Count<=256,"mate endpoint count outside bound");
                var Endpoints=Enumerable.Range(0,Count).Select(Index=>AssemblyMateEndpoint(Document,Mate.MateEntity(Index) as IMateEntity2,Index,Inputs)).ToArray();
                bool Warning=false; int Error=Feature.GetErrorCode2(out Warning);
                Mates.Add(Row("status","observed","feature_name",Feature.Name,"feature_type",Type,
                    "error_code",Error,"warning",Warning,"suppressed",Feature.IsSuppressed(),
                    "feature_reference",IdentityRef(Document,Feature),"mate_type",Mate.Type,"alignment",Mate.Alignment,
                    "endpoint_count",Count,"endpoints",Endpoints));
                Check(Mates.Count<=4096,"assembly mate count outside bound");
            }
            return Row("status","observed","mates",Mates,"scope","current_assembly_feature_tree","feature_filter","Mate prefix excluding MateGroup",
                "native_to_archive_correspondence","not_established");
    }
}
