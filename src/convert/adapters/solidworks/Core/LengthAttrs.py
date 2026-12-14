from convert.adapters.solidworks.Core.Extrusion.ReadLengthAttrs import ReadLengthAttrs
from convert.adapters.solidworks.Core.Native import NativeOperation


# owned extent metadata must keep primary secondary and start lengths distinct from unrelated feature radii
def LengthAttrs(Operation: NativeOperation, IsReversed: bool) -> dict[str, object]:
    Result = ReadLengthAttrs(
        Operation.kind, Operation.length_mm, Operation.termination_code, IsReversed
    )
    if Operation.start_offset_mm is not None:
        Result["start_offset_mm"] = Operation.start_offset_mm
        Result["start_condition"] = "offset"
    if Operation.second_length_mm is not None:
        Result["second_length_mm"] = Operation.second_length_mm
    if Operation.second_termination_code is not None:
        Result["second_termination_code"] = Operation.second_termination_code
        Result["both_directions"] = True
    return Result
