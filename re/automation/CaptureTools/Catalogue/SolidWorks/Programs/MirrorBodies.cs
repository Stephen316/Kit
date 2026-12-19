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
    static double[] MirrorBounds(IBody2 Body)
    {
        var Bounds=new double[6];
        for(int Index=0;Index<6;Index++) {
            var Direction=new double[3];Direction[Index%3]=Index<3?-1:1;double First=0,Second=0,Third=0;
            Check(Body.GetExtremePoint(Direction[0],Direction[1],Direction[2],out First,out Second,out Third),"Measure mirror body extreme");Bounds[Index]=new[]{First,Second,Third}[Index%3]*1000;
        }
        return Bounds;
    }

    static double[] MirrorMass(IBody2 Body)
    {
        var Mass=Body.GetMassProperties(1.0) as double[];
        Check(Mass!=null && Mass.Length==12 && Mass.All(Value=>!double.IsNaN(Value) && !double.IsInfinity(Value)) && Mass[3]>0 && Mass[4]>0 && Mass[5]>0,"Measure each mirror solid body independently at explicit density");
        return Mass;
    }

    static object MirrorBodyWitness(IBody2 Body,double[] Mass)
    {
        return Row("name",Body.Name,"mass_properties_si",Mass,"density_kg_m3",1.0,"volume_mm3",Mass[3]*1e9,"surface_area_mm2",Mass[4]*1e6,"center_of_mass_mm",Mass.Take(3).Select(Value=>Value*1000).ToArray(),"bounds_mm",MirrorBounds(Body),
            "face_count",Body.GetFaceCount(),"face_planar",Array(Body.GetFaces()).Cast<IFace2>().Select(Face=>(NativeCast<ISurface>(Face.GetSurface())).IsPlane()).ToArray(),
            "vertices_mm",Array(Body.GetVertices()).Cast<IVertex>().Select(Vertex=>Array(Vertex.GetPoint()).Select(Value=>Convert.ToDouble(Value)*1000).ToArray()).ToArray(),
            "curved_faces",Array(Body.GetFaces()).Cast<IFace2>().Where(Face=>!NativeCast<ISurface>(Face.GetSurface()).IsPlane()).Select(CurvedFaceWitness).ToArray());
    }
    // a curved face is judged by points evaluated on its own surface, since mass properties of approximated surfaces carry the approximation error
    static object CurvedFaceWitness(IFace2 Face)
    {
        var Surface=NativeCast<ISurface>(Face.GetSurface()); var Box=Array(Face.GetUVBounds()).Select(Convert.ToDouble).ToArray();
        var Points=new List<double[]>();
        for(int I=0;I<=8;I++) for(int J=0;J<=2;J++) {
            var At=Array(Surface.Evaluate(Box[0]+(Box[1]-Box[0])*I/8,Box[2]+(Box[3]-Box[2])*J/2,0,0)).Select(Convert.ToDouble).ToArray();
            Points.Add(At.Take(3).Select(Value=>Value*1000).ToArray());
        }
        return Row("surface",Surface.Identity(),"area_mm2",Face.GetArea()*1e6,"points_mm",Points.ToArray());
    }
}
