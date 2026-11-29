import re as RegexTools


# model selection must not inject flags or quoted runtime configuration fragments
def CheckModel(ModelName: str) -> str:
    if not RegexTools.fullmatch(r"[a-z][a-z0-9.-]{0,79}", ModelName):
        raise ValueError("Invalid review model name")
    return ModelName
