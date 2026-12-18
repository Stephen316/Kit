// SPDX-License-Identifier: MIT
using System;
using System.Collections.Generic;
using System.Linq;
using SolidWorks.Interop.sldworks;

public sealed partial class SolidWorksCapture
{
    object SketchFaceIdentity(IModelDoc2 Document,ISketch Sketch)
    {
        try {
            int Type=0;
            var Face=Sketch.GetReferenceEntity(ref Type) as IFace2;
            if(Type!=2) return Row("status","not_face","support_type",Type);
            if(Face==null) return Row("status","held","reason","missing face interface");
            var Owner=Face.GetFeature() as IFeature;
            if(Owner==null || String.IsNullOrEmpty(Owner.Name) || String.IsNullOrEmpty(Owner.GetTypeName2()))
                return Row("status","held","reason","missing current face owner");
            var Faces=Array(Owner.GetFaces()).Cast<IFace2>().ToArray();
            if(Faces.Length==0 || Faces.Length>256)
                return Row("status","held","reason","owner face enumeration unavailable or too large");
            var Same=Faces.Select(Item=>app.IsSame(Face,Item)==1).ToArray();
            if(Same.Count(Item=>Item)!=1)
                return Row("status","held","reason","selected face is not unique in current owner");
            var Selected=System.Array.FindIndex(Same,Item=>Item);
            var Rows=new List<object>();
            for(int Index=0;Index<Faces.Length;Index++) {
                var Item=Faces[Index];
                Rows.Add(Row("index",Index,"is_selected",Same[Index],"reference",IdentityRef(Document,Item),"numeric_identity",FaceNumericIdentity(Item),
                    "normal",Item.Normal,"area_m2",Item.GetArea(),"box_m",Item.GetBox()));
            }
            return Row("status","measured","support_type",Type,"owner_scope","current_native_feature",
                "feature_name",Owner.Name,"feature_type",Owner.GetTypeName2(),"owner_reference",IdentityRef(Document,Owner),
                "selected_reference",IdentityRef(Document,Face),"selected_numeric_identity",FaceNumericIdentity(Face),"selected_face_index",Selected,"faces",Rows,
                "identity_scope","same_document_same_capture","archive_occurrence",null,
                "native_to_archive_correspondence","not_established");
        } catch(Exception) {
            return Row("status","held","reason","native face identity query failed");
        }
    }
}
