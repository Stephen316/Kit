// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    IFace2 AssemblyPositiveCap(IComponent2 Component)
    { return AssemblyPositiveFace(Component,2); }

    IFace2 AssemblyPositiveFace(IComponent2 Component,int Axis)
    {
        object Info;
        var Bodies=Array(Component.GetBodies3(0,out Info)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1,"mate fixture requires one solid body");
        var Faces=Array(Bodies[0].GetFaces()).Cast<IFace2>().Where(Face=>{
            var Surface=Face.GetSurface() as ISurface;
            if(Surface==null || !Surface.IsPlane()) return false;
            var Normal=Array(Face.Normal).Select(Convert.ToDouble).ToArray();
            return Normal.Length==3 && Enumerable.Range(0,3).All(Index=>Math.Abs(Normal[Index]-(Index==Axis?1:0))<1e-8);
        }).ToArray();
        Check(Faces.Length==1,"mate fixture requires one positive planar face");
        return Faces[0];
    }

    void AssemblyParallelFaces(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters)
    { AssemblyFaceMate(Document,ConfigurationPath,Parameters,3); }

    void AssemblyCoincidentFaces(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters)
    { AssemblyFaceMate(Document,ConfigurationPath,Parameters,0); }

    void AssemblyPerpendicularFaces(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters)
    { AssemblyFaceMate(Document,ConfigurationPath,Parameters,2); }

    void AssemblyFaceMate(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters,int MateType)
    {
        CheckPrerequisites(ConfigurationPath);
        var Components=new[]{"first_component","second_component"}.Select(Name=>AssemblyComponent(Document,AssemblyDependency(ConfigurationPath,Parameters,Name))).ToArray();
        var Faces=new[]{AssemblyPositiveCap(Components[0]),AssemblyPositiveFace(Components[1],MateType==2?1:2)};
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData();
        Check(Selection!=null,"mate fixture selection data unavailable"); Selection.Mark=1;
        Document.ClearSelection2(true);
        try {
            Check(((IEntity)Faces[0]).Select4(false,Selection) && ((IEntity)Faces[1]).Select4(true,Selection),"select mate fixture faces");
            int Error=0;
            var Mate=NativeCast<IAssemblyDoc>(Document).AddMate5(MateType,0,false,0,0,0,0,0,0,0,0,false,false,0,out Error);
            Check(Mate!=null && Error==0 && Mate.Type==MateType && Mate.GetMateEntityCount()==2,"create face mate");
            var Entities=Enumerable.Range(0,2).Select(Index=>Mate.MateEntity(Index) as IMateEntity2).ToArray();
            Check(Entities.All(Entity=>Entity!=null),"mate fixture entity unavailable");
            foreach(int Index in Enumerable.Range(0,2)) {
                Check(Entities.Count(Entity=>app.IsSame(Entity.Reference,Faces[Index])==1 &&
                    app.IsSame(Entity.ReferenceComponent,Components[Index])==1)==1,"mate fixture selected endpoint differs");
            }
        } finally { Document.ClearSelection2(true); }
        Rebuild(Document); CheckPrerequisites(ConfigurationPath);
    }
}
