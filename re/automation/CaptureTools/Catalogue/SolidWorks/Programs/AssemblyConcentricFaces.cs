// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    IFace2 AssemblyUniqueCylinder(IComponent2 Component)
    {
        object Info;
        var Bodies=Array(Component.GetBodies3(0,out Info)).Cast<IBody2>().ToArray();
        Check(Bodies.Length==1,"concentric fixture requires one solid body");
        var Faces=Array(Bodies[0].GetFaces()).Cast<IFace2>().Where(Face=>{
            var Surface=Face.GetSurface() as ISurface;
            return Surface!=null && Surface.IsCylinder();
        }).ToArray();
        Check(Faces.Length==1,"concentric fixture requires one cylindrical face");
        return Faces[0];
    }

    void AssemblyConcentricFaces(IModelDoc2 Document,string ConfigurationPath,Dictionary<string,object> Parameters)
    {
        CheckPrerequisites(ConfigurationPath);
        var Components=new[]{"first_component","second_component"}.Select(Name=>AssemblyComponent(Document,AssemblyDependency(ConfigurationPath,Parameters,Name))).ToArray();
        var Faces=Components.Select(AssemblyUniqueCylinder).ToArray();
        var Selection=NativeCast<ISelectionMgr>(Document.SelectionManager).CreateSelectData();
        Check(Selection!=null,"concentric fixture selection data unavailable"); Selection.Mark=1;
        Document.ClearSelection2(true);
        try {
            Check(((IEntity)Faces[0]).Select4(false,Selection) && ((IEntity)Faces[1]).Select4(true,Selection),"select concentric fixture faces");
            int Error=0;
            var Mate=NativeCast<IAssemblyDoc>(Document).AddMate5(1,0,false,0,0,0,0,0,0,0,0,false,false,0,out Error);
            Check(Mate!=null && Error==0 && Mate.Type==1 && Mate.GetMateEntityCount()==2,"create concentric face mate");
            var Entities=Enumerable.Range(0,2).Select(Index=>Mate.MateEntity(Index) as IMateEntity2).ToArray();
            Check(Entities.All(Entity=>Entity!=null),"concentric fixture entity unavailable");
            foreach(int Index in Enumerable.Range(0,2))
                Check(Entities.Count(Entity=>app.IsSame(Entity.Reference,Faces[Index])==1 &&
                    app.IsSame(Entity.ReferenceComponent,Components[Index])==1)==1,"concentric fixture selected endpoint differs");
        } finally { Document.ClearSelection2(true); }
        Rebuild(Document); CheckPrerequisites(ConfigurationPath);
    }
}
