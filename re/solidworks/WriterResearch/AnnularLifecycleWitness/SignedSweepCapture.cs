using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    void MeasureSignedSweep(IModelDoc2 doc, Dictionary<string,object> row)
    {
        var feature = AnnularFeature(doc,"Revolution");
        var profile = AnnularFeature(doc,"AnnulusProfile");
        var parents = Array(feature.GetParents()).Cast<IFeature>().Select(parent=>parent.Name).ToArray();
        var body = Array(((IPartDoc)doc).GetBodies2(0,false)).Cast<IBody2>().Single();
        var mass = (IMassProperty2)doc.Extension.CreateMassProperty2();
        mass.UseSystemUnits = true;
        Check(mass.Recalculate(),"Read signed sweep surface area");
        var definition = (IRevolveFeatureData2)feature.GetDefinition();
        Check(definition.AccessSelections(doc,null),"Read actual selected revolve axis");
        try {
            var axis = definition.Axis as ISketchSegment;
            Check(axis!=null && axis.ConstructionGeometry,"Revolution axis must be a construction segment");
            var sketch = (ISketch)profile.GetSpecificFeature2();
            var ownedAxis = Array(sketch.GetSketchSegments()).Cast<ISketchSegment>()
                .Single(segment=>segment.ConstructionGeometry);
            Check(Array(axis.GetID()).SequenceEqual(Array(ownedAxis.GetID())), "Selected axis differs from the meridian axis");
            row["signed_sweep"] = Row("axis_id",axis.GetID(),"profile_axis_id",ownedAxis.GetID(),
                "parents",parents,"axis_type",definition.GetAxisType(),"operation_type",definition.Type,
                "is_boss",definition.IsBossFeature(),"thin",definition.IsThinFeature(),
                "topology",new[]{body.GetFaceCount(),body.GetEdgeCount(),body.GetVertexCount()},
                "surface_area_mm2",mass.SurfaceArea*1e6);
        } finally { definition.ReleaseSelectionAccess(); }
    }
}
