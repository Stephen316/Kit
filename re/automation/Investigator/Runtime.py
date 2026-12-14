import os
import platform
from Investigator.Privacy import check_public


class RuntimeNotReady(ValueError):
    def __init__(self, component):
        self.component = component
        super().__init__(component)


def inspect_runtime(spec):
    facts = {"python": platform.python_version(), "numerical_inference": "unavailable", "windows_native": "not_required"}
    try:
        from InferenceSearch import search_fields
        import numpy

        if not callable(search_fields):
            raise ImportError("numerical search entrypoint unavailable")
        facts.update(numerical_inference="available", numpy=numpy.__version__)
    except ImportError:
        if spec["catalogues"]:
            raise RuntimeNotReady("numerical_inference")
    if spec["host"] is not None and os.name == "nt":
        try:
            import win32api
            import win32con
            import win32event
            import win32job
            import win32process
        except ImportError:
            raise RuntimeNotReady("windows_native_supervision")
        facts["windows_native"] = "available"
    return check_public(facts)
