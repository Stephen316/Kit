KKind = "capture.sketch-creation-order.solidworks"
KRule = "SketchCreationOrder@1"


def check_request(value):
    if (set(value) != {"schema", "role", "recipe", "reverse_second"}
        or value["schema"] != "kit-sketch-creation-order-request/1"
        or value["role"] != "authoring-control" or value["recipe"] != "P03CreationOrder"
        or type(value["reverse_second"]) is not bool):
        raise ValueError("registered bounded creation-order authoring request required")
    return value


def planned_sequence(second, reverse):
    points = [[0.013, 0.017, 0.0], [0.054, 0.017, 0.0], [0.054, 0.040, 0.0], [0.013, 0.040, 0.0]]
    return [{"logical_edge": edge, "call": "ISketchManager.CreateLine",
             "arguments_m": [*points[(edge + 1) % 4 if reverse else edge], *points[edge if reverse else (edge + 1) % 4]]}
            for edge in ([2, 0, 3, 1] if second else [0, 1, 2, 3])]
