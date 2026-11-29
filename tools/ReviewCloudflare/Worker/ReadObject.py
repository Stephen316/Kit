from typing import cast


# json boundaries need explicit object validation before nested privileged metadata is used
def ReadObject(Value: object) -> dict[str, object]:
    if not isinstance(Value, dict):
        raise ValueError("Expected JSON object")
    Values = cast(dict[object, object], Value)
    if not all(isinstance(Entry, str) for Entry in Values):
        raise ValueError("Expected JSON object keys")
    return {str(Entry): Content for Entry, Content in Values.items()}
