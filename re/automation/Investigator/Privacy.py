import json
import re


PRIVATE = re.compile(r"(?i)(?:[a-z]:[\\/]|/(?:home|users|mnt|tmp)/|\\\\[^\\\s]+\\)")
PAYLOAD = re.compile(r"(?:[0-9a-fA-F]{128,}|[A-Za-z0-9+/]{256,}={0,2})")
SECRET = re.compile(r"(?i)(?:(?:api[_-]?key|password|access[_-]?token|client[_-]?secret)\s*[:=]\s*\S+|(?:sk-|ghp_|github_pat_)[a-z0-9_-]{16,}|bearer\s+[a-z0-9._-]{16,})")


def public_source(text):
    lines = text.splitlines(keepends=True)
    hidden = []
    for index, line in enumerate(lines):
        if PRIVATE.search(line) or PAYLOAD.search(line) or SECRET.search(line):
            lines[index] = "[local-only source line omitted]\n"
            hidden.append(index + 1)
    return "".join(lines), hidden


def public_text(text):
    if not isinstance(text, str) or PRIVATE.search(text) or SECRET.search(text) or PAYLOAD.search(text):
        raise ValueError("text is outside the public research boundary")
    return text


def clean_error(error, tool=None):
    guidance = {
        "stream_inventory": "reuse three distinct supported native readback controls; inspect pending repairs and registered native_recipes before requesting missing controls",
        "correlate": "inspect measured controls and select a valid opaque stream with a narrower bounded span",
        "capture": "inspect registered modes and domains and any previously owned capture before requesting controls",
        "resume_capture": "inspect the owned capture status; only a saved interrupted prepared run can resume",
        "stage_edit": "read the current source pin and check allowed spans and path boundaries",
        "create_note": "choose a new maintained note path with no link ancestors or existing file",
        "verify": "inspect the selected failure group and stage a decoder edit before isolated qualification",
        "publish": "obtain current successful decoder qualification a maintained change note and the exact published controller base",
    }
    return {"status": "tool_error", "error_class": type(error).__name__,
            "action": guidance.get(tool, "inspect source or choose a supported evidence tool; detailed error retained locally")}


def project_numbers(value, *, depth=0):
    if depth > 10:
        return None
    keys = {"body_count", "volume_mm3", "surface_area_mm2", "center_of_mass_mm", "bbox_mm",
            "mass_properties", "bounds_mm", "native_dimensions", "dimensions", "feature_count",
            "sketch_count", "radius_mm", "depth_mm", "width_mm", "height_mm", "thickness_mm",
            "distance_mm", "angle_deg", "factor", "dx_mm", "dy_mm", "dz_mm"}
    if type(value) in (int, float, bool) or value is None:
        return value
    if isinstance(value, list):
        return [project_numbers(item, depth=depth + 1) for item in value[:32]]
    if isinstance(value, dict):
        return {key: project_numbers(item, depth=depth + 1) for key, item in value.items() if key in keys}
    return None


def check_public(value):
    json.dumps(value, ensure_ascii=False, allow_nan=False)
    pending = [(value, 0)]
    visited = 0
    while pending:
        item, depth = pending.pop()
        visited += 1
        if depth > 64 or visited + len(pending) > 200000:
            raise ValueError("public research projection exceeds its structural limit")
        if isinstance(item, str):
            public_text(item)
        elif isinstance(item, dict):
            pending.extend((child, depth + 1) for pair in item.items() for child in pair)
        elif isinstance(item, (list, tuple)):
            pending.extend((child, depth + 1) for child in item)
    return value
