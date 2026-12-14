import os
from pathlib import Path
import shutil
import tempfile


def check_disk_floor():
    value = os.environ.get("KIT_DESKTOP_MIN_SYSTEM_FREE_BYTES")
    if value is None:
        return
    if not value.isdecimal() or not 512 * 1024 * 1024 <= int(value) <= 64 * 1024 * 1024 * 1024:
        raise ValueError("invalid explicit native system disk reserve")
    system = Path(os.environ.get("SystemDrive", "C:") + "/")
    temporary = Path(tempfile.gettempdir()).resolve(strict=True)
    system_free = shutil.disk_usage(system).free
    temporary_free = shutil.disk_usage(temporary).free
    if temporary.drive.lower() == system.drive.lower():
        raise ValueError("guarded native smoke requires temporary storage on another drive")
    if system_free < int(value) or temporary_free < 4 * 1024 * 1024 * 1024:
        raise RuntimeError("native admission blocked by explicit disk reserve: system=" + str(system_free) + " temp=" + str(temporary_free))


if __name__ == "__main__":
    import json
    import sys
    try:
        check_disk_floor()
        print(json.dumps({"status": "admitted", "native_launches": 0}))
    except (OSError, ValueError, RuntimeError) as error:
        print(json.dumps({"status": "blocked", "error": str(error), "native_launches": 0}))
        sys.exit(2)
