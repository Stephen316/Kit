"""Generate the active analytic annular body independently of its warm history attachment."""

import base64
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import sys


@dataclass(frozen=True)
class AnnularTerminalGeometry:
    boss: object
    atom: object
    local_payload: bytes
    wire: dict


def build_annular_terminal_geometry(reader, generation, intent, support, atom):
    """Bind the physical annulus to this Boss before transporting analytic construction input."""
    from BlindBossRecords import require_intent
    from ProfileFraming import PrincipalSupport
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass

    require_intent(generation, intent)
    if atom is not intent.output_atom:
        raise ValueError("the terminal geometry requires the actual output atom")
    if (type(support) is not PrincipalSupport or support.profile is not intent.profile
            or type(support.datum) is not ArchiveNode or type(support.part) is not ArchiveNode
            or intent.profile.FieldsValue.get("datum") is not support.datum
            or intent.profile.FieldsValue.get("owner") is not support.part
            or support.datum.ClassValue != RuntimeClass("moRefPlane_c", 1)
            or support.part.ClassValue != RuntimeClass("moPart_c", 1)
            or type(support.datum.FieldsValue.get("f08")) is not int
            or support.datum.FieldsValue["f08"] != 2):
        raise ValueError("the terminal geometry requires the actual local Front-plane support")
    model = intent.sketch
    request = {
        "center_m": model.center_m,
        "outer_radius_m": model.outer_radius_m,
        "inner_radius_m": model.inner_radius_m,
        "depth_mm": intent.depth_mm,
    }
    script = Path(__file__).with_name("RunAnnularTerminalGeometry121.py")
    result = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", str(script), str(reader), "generate"],
        input=json.dumps(request, allow_nan=False).encode(), timeout=45,
    ))
    return AnnularTerminalGeometry(intent, atom, base64.b64decode(result["local"], validate=True), result["wire"])
