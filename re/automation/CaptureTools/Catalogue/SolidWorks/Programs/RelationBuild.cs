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
    // SketchRelationManager.AddRelation crashes the attached SOLIDWORKS process, so relations use the
    // documented selection route: IModelDoc2.SketchAddConstraints with the swConstraintType_e name.
    void AddNativeRelation(ISketch Sketch,int Kind,params object[] Entities)
    {
        Func<int> Count=()=>Array(Sketch.RelationManager.GetRelations(0)).Cast<ISketchRelation>().Count(Relation=>Relation.GetRelationType()==Kind);
        var Before=Count();
        var Document=app.IActiveDoc2; var Name=Enum.GetName(typeof(SolidWorks.Interop.swconst.swConstraintType_e),Kind);
        Check(Name!=null,"Name native relation "+Kind);
        Document.ClearSelection2(true);
        foreach(var Entity in Entities) Check(Entity is IEntity?((IEntity)Entity).Select4(true,null):Entity is ISketchSegment?((ISketchSegment)Entity).Select4(true,null):((ISketchPoint)Entity).Select4(true,null),"Select native relation operand");
        Document.SketchAddConstraints(Name.Replace("swConstraintType_","sg"));
        Document.ClearSelection2(true);
        Check(Count()==Before+1,"Create requested native relation "+Name);
    }
    ISketchPoint RelationPoint(IModelDoc2 Document,double X,double Y,double Z=0)
    {
        var Point=NativeCast<ISketchPoint>(Document.SketchManager.CreatePoint(X*.001,Y*.001,Z*.001));
        Check(Point!=null,"Create relation operand point"); return Point;
    }
    ISketchSegment RelationCircle(IModelDoc2 Document,double X,double Y,double Radius)
    {
        var Circle=NativeCast<ISketchSegment>(Document.SketchManager.CreateCircleByRadius(X*.001,Y*.001,0,Radius*.001));
        Check(Circle!=null,"Create relation operand circle"); return Circle;
    }
    ISketch BeginRelation3D(IModelDoc2 Document)
    {
        Document.ClearSelection2(true); Document.SketchManager.Insert3DSketch(true);
        var Sketch=NativeCast<ISketch>(Document.GetActiveSketch2());
        Check(Sketch!=null && Sketch.Is3D(),"Begin native 3D relation sketch"); return Sketch;
    }
    void EndRelation3D(IModelDoc2 Document,ISketch Sketch,string Name)
    {
        Document.SketchManager.Insert3DSketch(true);
        var Feature=NativeCast<IFeature>(Sketch); Feature.Name=Name;
        Check(Feature.Name==Name && Document.GetActiveSketch2()==null,"Close native 3D relation sketch");
    }
    void RelationBuild(IModelDoc2 Document,Dictionary<string,object> Program)
    {
        string Recipe=TextValue(MapValue(Program["profile"]),"recipe");
        if(Recipe=="rel-normal") ProgramSeed(Document,MapValue(Program["seed"]),"XY");
        ISketchSegment PierceLine=null;
        var Manager=Document.SketchManager; bool Previous=Manager.AddToDB;
        try {
            if(Recipe=="rel-pierce") {
                var Support=BeginRelation3D(Document); Manager.AddToDB=true;
                PierceLine=NativeCast<ISketchSegment>(Manager.CreateLine(.01,.01,-.005,.01,.01,.005));
                Check(PierceLine!=null,"Create 3D pierce support"); AddNativeRelation(Support,17,PierceLine);
                Manager.AddToDB=Previous; EndRelation3D(Document,Support,"PierceSupport");
            }
            bool ThreeD=Recipe=="rel-normal" || Recipe=="rel-along-axis";
            var Sketch=ThreeD?BeginRelation3D(Document):BeginSketch(Document,"XY",null);
            Manager.AddToDB=true;
            if(Recipe=="rel-normal" || Recipe=="rel-along-axis") {
                var Segment=NativeCast<ISketchSegment>((Recipe=="rel-normal"?Manager.CreateLine(.02,.01,.01,.022,.011,.02):Manager.CreateLine(0,0,0,.001,.002,.02)));
                Check(Segment!=null,"Create 3D relation line");
                AddNativeRelation(Sketch,17,NativeCast<ISketchLine>(Segment).IGetStartPoint2());
                if(Recipe=="rel-normal") {
                    var Body=Array(NativeCast<IPartDoc>(Document).GetBodies2(0,false)).Cast<IBody2>().Single();
                    var Face=Array(Body.GetFaces()).Cast<IFace2>().Single(Item=> {
                        var Normal=Item.Normal as double[];
                        return Normal!=null && Normal.Length==3 && Math.Abs(Normal[0])+Math.Abs(Normal[1])+Math.Abs(Normal[2]-1)<1e-8;
                    });
                    AddNativeRelation(Sketch,45,Segment,Face);
                } else AddNativeRelation(Sketch,50,Segment);
            } else if(Recipe=="rel-pierce") {
                AddNativeRelation(Sketch,40,RelationPoint(Document,8,9),PierceLine);
            } else if(Recipe=="rel-coincident" || Recipe=="rel-midpoint") {
                var Line=SketchLine(Document,0,0,20,0); AddNativeRelation(Sketch,17,Line);
                AddNativeRelation(Sketch,Recipe=="rel-coincident"?9:12,RelationPoint(Document,Recipe=="rel-coincident"?10:8,1),Line);
            } else if(Recipe=="rel-horizontal" || Recipe=="rel-vertical") {
                var Line=Recipe=="rel-horizontal"?SketchLine(Document,0,0,20,3):SketchLine(Document,0,0,3,20);
                AddNativeRelation(Sketch,17,NativeCast<ISketchLine>(Line).IGetStartPoint2());
                AddNativeRelation(Sketch,Recipe=="rel-horizontal"?4:5,Line);
            } else if(Recipe=="rel-fixed") {
                AddNativeRelation(Sketch,17,SketchLine(Document,3,4,13,4));
            } else if(Recipe=="rel-parallel" || Recipe=="rel-perpendicular" || Recipe=="rel-collinear") {
                var First=SketchLine(Document,0,0,Recipe=="rel-collinear"?10:20,Recipe=="rel-parallel"?10:0);
                AddNativeRelation(Sketch,17,First);
                var Second=Recipe=="rel-parallel"?SketchLine(Document,0,10,20,18):Recipe=="rel-perpendicular"?SketchLine(Document,10,0,12,15):SketchLine(Document,15,2,25,2);
                if(Recipe!="rel-collinear") AddNativeRelation(Sketch,17,NativeCast<ISketchLine>(Second).IGetStartPoint2());
                AddNativeRelation(Sketch,Recipe=="rel-parallel"?7:Recipe=="rel-perpendicular"?8:27,First,Second);
            } else if(Recipe=="rel-tangent" || Recipe=="rel-concentric") {
                var Circle=RelationCircle(Document,0,0,10); AddNativeRelation(Sketch,17,Circle);
                if(Recipe=="rel-tangent") {
                    var Line=SketchLine(Document,-15,12,15,12); AddNativeRelation(Sketch,4,Line);
                    AddNativeRelation(Sketch,6,Circle,Line);
                } else {
                    var Second=RelationCircle(Document,2,1,5);
                    Document.ClearSelection2(true); Select(Second); SetName(Document.IAddDiameterDimension2(.02,.02,0),"second_diameter_mm",.01);
                    AddNativeRelation(Sketch,10,Circle,Second);
                }
            } else if(Recipe=="rel-equal") {
                var First=SketchLine(Document,0,0,20,0); AddNativeRelation(Sketch,4,First);
                AddNativeRelation(Sketch,17,NativeCast<ISketchLine>(First).IGetStartPoint2()); EdgeDimension(Document,First,"reference_length_mm",.02);
                var Second=SketchLine(Document,0,10,15,10); AddNativeRelation(Sketch,4,Second);
                AddNativeRelation(Sketch,17,NativeCast<ISketchLine>(Second).IGetStartPoint2()); AddNativeRelation(Sketch,14,First,Second);
            } else if(Recipe=="rel-symmetric") {
                var Axis=SketchLine(Document,0,-10,0,10,true); AddNativeRelation(Sketch,17,Axis);
                var First=RelationPoint(Document,5,5); AddNativeRelation(Sketch,17,First);
                AddNativeRelation(Sketch,11,First,RelationPoint(Document,-4,6),Axis);
            } else {
                Check(Recipe=="rel-equal-curvature","Unbound relation builder");
                var Arc=NativeCast<ISketchSegment>(Manager.CreateArc(0,.01,0,0,0,0,.01,.01,0,1));
                Check(Arc!=null,"Create curvature reference arc"); AddNativeRelation(Sketch,17,Arc);
                var Spline=NativeCast<ISketchSegment>(Manager.CreateSpline(new[]{0.0,0.0,0.0,-.01,.001,0.0,-.02,.01,0.0}));
                Check(Spline!=null,"Create curvature spline operand"); AddNativeRelation(Sketch,61,Arc,Spline);
            }
            Manager.AddToDB=Previous;
            if(ThreeD) EndRelation3D(Document,Sketch,"RecipeProfile"); else {
                Check(new[]{2,3}.Contains(Sketch.GetConstrainedStatus()),"Relation sketch has no valid solution");
                Document.ClearSelection2(true); Manager.InsertSketch(true); NativeCast<IFeature>(Sketch).Name="RecipeProfile";
            }
        } finally { Manager.AddToDB=Previous; }
    }
}
