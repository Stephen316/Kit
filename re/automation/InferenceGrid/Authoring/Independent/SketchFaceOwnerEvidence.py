# SPDX-License-Identifier: MIT
"""Compare a source-bound P04 face-owner receipt to the typed historical selection."""
from hashlib import sha256

from OperationFields import Require
from SketchFeatureRectangles import Typed


def Compare(sample):
    try:
        raw=sample["raw"]
        Require(isinstance(raw,bytes) and sha256(raw).hexdigest()==sample["source"],"source pin differs")
        native=sample["native"]
        Require(isinstance(sample.get("checkpoint"),str) and sample["checkpoint"],"missing receipt checkpoint")
        owners=Typed(raw)
        Require(len(owners)==2 and all(o["context"]=="P04" for o in owners),"outside P04 scope")
        face=[o for o in owners if o["shape"][2]=="face"]
        Require(len(face)==1 and face[0]["support_selection"],"ambiguous typed face selection")
        from convert import open_document
        doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
        typed_sketch=[s for s in doc.sketches if s.id==face[0]["owner"]]
        typed_boss=[f for f in doc.feature_timeline if f.id==face[0]["support_selection"]["owner"]]
        Require(len(typed_sketch)==len(typed_boss)==1 and typed_sketch[0].name and typed_boss[0].name,
                "ambiguous typed feature identities")
        sketches=[s for s in native["sketches"] if s.get("name")==typed_sketch[0].name]
        Require(len(sketches)==1 and sketches[0].get("support_type")==2,"native face sketch differs")
        receipt=sketches[0].get("support_face_owner")
        Require(isinstance(receipt,dict) and receipt.get("status")=="measured" and receipt.get("support_type")==2,
                "native face owner receipt absent or held")
        name=receipt.get("feature_name");kind=receipt.get("feature_type")
        Require(isinstance(name,str) and name and isinstance(kind,str) and kind,"native face owner identity missing")
        matches=[f for f in native["feature_tree"] if f.get("name")==name]
        Require(len(matches)==1 and matches[0].get("type")==kind and not any(matches[0].get(k) for k in ("suppressed","error_code","warning")),
                "native face owner feature is missing, ambiguous or unhealthy")
        Require(name==typed_boss[0].name and kind=="Extrusion" and typed_boss[0].attributes.get("native_type")==kind,
                "native and typed face owners differ")
        return dict(status="matched",source=sample["source"],checkpoint=sample["checkpoint"],
                    sketch=face[0]["owner"],owner=typed_boss[0].id,native_name=name,native_type=kind,
                    basis="caller_bound_native_receipt",publication=False,native_acceptance="not_established")
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError) as exc:
        return dict(status="held",reason=str(exc)[:240],publication=False,native_acceptance="not_established")
