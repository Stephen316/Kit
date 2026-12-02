from typing import cast as TypeCast


# synthetic acceptance inputs isolate later guards without changing retained native receipts
def SetProbeSolids(Value: object) -> None:
    if isinstance(Value, dict):
        Fields = TypeCast(dict[str, object], Value)
        Bodies = Fields.get("bodies")
        if isinstance(Bodies, list):
            for Solid in TypeCast(list[object], Bodies):
                if isinstance(Solid, dict):
                    TypeCast(dict[str, object], Solid)["solid"] = True
        for Child in Fields.values():
            SetProbeSolids(Child)
    elif isinstance(Value, list):
        for Child in TypeCast(list[object], Value):
            SetProbeSolids(Child)
