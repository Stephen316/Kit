// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    const string TangentBoundarySchema = "kit-solidworks-tangent-fillet-boundary/1";

    static double TangentBoundaryAngle(Dictionary<string,object> Request, string Schema)
    {
        if (Schema == TangentFixtureSchema) return 0;
        Check(Schema == TangentBoundarySchema, "Unexpected tangent boundary schema");
        object Value = Request["exit_angle_deg"];
        Check(Value is int || Value is long || Value is double || Value is decimal,"Invalid tangent boundary exit angle");
        double Angle = NumberValue(Request,"exit_angle_deg");
        Check(Angle >= 18 && Angle <= 24,"Tangent boundary exit angle must be between 18 and 24 degrees");
        return Angle;
    }

    static double TangentBoundaryMeasuredExit(IBody2 Body,TangentFixturePlan Plan)
    {
        var Edges=Array(Body.GetEdges()).Cast<IEdge>().Select(FilletEndpoints).ToArray();
        var Continuation=Edges[TangentFilletEdgeIndex(Edges,new[]{Plan.Top(3),Plan.Top(4)})];
        double Angle=Math.Atan2(Math.Abs(Continuation[0][1]-Continuation[1][1]),Math.Abs(Continuation[0][0]-Continuation[1][0]))*180/Math.PI;
        Check(Math.Abs(Angle-Plan.ExitAngle)<1e-5,"Native seed did not preserve the sharp exit junction");
        return Angle;
    }

    static bool TangentBoundaryContinuation(double[] Cylinder,TangentFixturePlan Plan)
    {
        double Angle=Plan.ExitAngle*Math.PI/180, Ux=-Math.Cos(Angle), Uy=-Math.Sin(Angle);
        double Side=(Cylinder[0]-(Plan.Width-Plan.Corner))*-Uy+(Cylinder[1]-Plan.Height)*Ux;
        return Math.Abs(Cylinder[5])<1e-9 && Math.Abs(Math.Abs(Cylinder[3]*Ux+Cylinder[4]*Uy)-1)<1e-9
            && Math.Abs(Side-Plan.Radius)<1e-8;
    }

    static bool TangentBoundaryCorner(double[] Bounds,TangentFixturePlan Plan)
    {
        return Bounds!=null && Bounds.Length==6 && Bounds[0]>=Plan.Width-Plan.Corner-Plan.Radius-1e-8
            && Bounds[1]>=Plan.Height-Plan.Corner-Plan.Radius-1e-8 && Bounds[2]>=Plan.Depth-Plan.Radius-1e-8;
    }

    static string TangentBoundaryHold(Dictionary<string,object>[] Observations)
    {
        var Seed=Observations[0]; var Off=Observations[1]; var On=Observations[2];
        if(NumberValue(Seed,"volume_mm3")<=NumberValue(Off,"volume_mm3")+1e-5
            || NumberValue(Off,"volume_mm3")<=NumberValue(On,"volume_mm3")+1e-5
            || (int)Off["authored_blends"]==0 || (int)On["authored_blends"]==0
            || (int)Off["continuation_blends"]!=0 || (int)Off["corner_tori"]!=0 || (int)On["corner_tori"]==0)
            return "Rebuilt boundary fixture has no independently measured smooth-entry contrast";
        return null;
    }
}
