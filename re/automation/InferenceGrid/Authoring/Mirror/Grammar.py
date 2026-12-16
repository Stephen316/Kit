# SPDX-License-Identifier: MIT
from dataclasses import replace

from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField as F
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.PlaneRefFields import (
    KPlaneRefFields,
)


def plane(name):
    return (
        F("Scalar", "has_" + name, "i32"),
        F(
            "Branch",
            "has_" + name,
            ModeValue="Nonzero",
            BodyValue=(
                F("Embed", name + "_point", "mgPoint_c.restore"),
                F("Embed", name + "_normal", "mgVector_c.restore"),
            ),
        ),
    )


layouts = {
    "moMirrorSolid_c": (
        F("Base", "moBodyFeature_c"),
        F("Node", "f808", "moCompFace_c"),
        F("Scalar", "f810", "i32"),
        *plane("f818"),
        F("Embed", "f828", "rf.suObArray"),
        F("Embed", "f848", "rf.suObArray"),
        F("Scalar", "f9c0", "i32"),
        F("Node", "f9a8", "moSurfaceRef_w"),
        F("Node", "f9d0", "moMatrixIndexHelper_c"),
        F("Scalar", "f9bc", "u8"),
        F("Scalar", "f9c4", "i32"),
        F("Scalar", "f9f8", "u8"),
        F("Scalar", "f9c8", "u8"),
        F("Scalar", "f9cc", "u8"),
        F("Embed", "f888", "rf.suObList"),
        F(
            "Array",
            "f8d0",
            "i32",
            BodyValue=(F("Scalar", "v", "i32"),),
            ModeValue="Positive",
        ),
        F("Scalar", "f9b8", "u8"),
        F("Node", "f9b0", "moSurfaceRef_w"),
        *plane("f820"),
    ),
    "moMatrixIndexHelper_c": (
        F("Embed", "f10", "rf.suObArray"),
        F("Embed", "f30", "rf.suObArray"),
        F("Scalar", "f08", "i32"),
    ),
}
schemas = {"moMirrorSolid_c": (1,), "moMatrixIndexHelper_c": (1,)}
virtuals = {
    ("moMirrorSolid_c", 1000): "moFeature_c.SerializeXmlData",
    ("moMirrorSolid_c", 1016): True,
    ("moMirrorSolid_c", 1208): "moConcept_c.SerializeLWData",
    ("moMirrorSolid_c", 1216): "moConcept_c.SerializeResolvedData",
}

layouts.update(
    {
        "moCompSolidBody_c": (
            F("Base", "moCompRef_c"),
            F("Node", "ff0", "moFaceRef_c"),
            F(
                "Array",
                "f110",
                "i32",
                BodyValue=(F("Scalar", "v", "i32"),),
                ModeValue="Positive",
            ),
            F("Scalar", "f108", "i32"),
            F("Scalar", "f104", "i32"),
            F("Scalar", "f100", "i32"),
        ),
        "moPlaneRef_w": KPlaneRefFields,
        "suUIntArray": (
            F("Scalar", "n", "i32"),
            F("Scalar", "grow", "i32"),
            F(
                "Repeat",
                "items",
                CountValue="n",
                ModeValue="Positive",
                BodyValue=(F("Scalar", "v", "u32"),),
            ),
        ),
    }
)
schemas.update({"moCompSolidBody_c": (1,), "moPlaneRef_w": (1,), "suUIntArray": (1,)})


def Extend(context):
    atom = tuple(
        (
            replace(
                r, BodyValue=(F("Scalar", "key", "u32"), F("Scalar", "value", "u32"))
            )
            if r.NameValue == "f400"
            else r
        )
        for r in context.LayoutsValue["moAtomFeature_c"]
    )
    return replace(
        context,
        LayoutsValue={**context.LayoutsValue, **layouts, "moAtomFeature_c": atom},
        SchemasValue={**context.SchemasValue, **schemas},
        VirtualValue={**context.VirtualValue, **virtuals},
    )
