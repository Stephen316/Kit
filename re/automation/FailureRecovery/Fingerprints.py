# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
import ast
import sys
from hashlib import sha256
from pathlib import Path

from Records import digest


def SourceFingerprint(root, stage):
    root = Path(root).resolve(strict=True)
    if stage == "public_decode_document":
        paths = [
            path
            for path in (root / "src").rglob("*")
            if path.is_file()
            and "__pycache__" not in path.parts
            and path.suffix != ".pyc"
        ]
        paths.extend(root / name for name in ("pyproject.toml", "uv.lock"))
        paths.append(root / "re/automation/FailureRecovery/PublicDocument.py")
        paths.extend(
            root / "re/automation/FailureRecovery" / name
            for name in ("DecodeCache.py", "Store.py", "Schema.sql")
        )
    elif stage == "research_evidence":
        paths = [
            path
            for path in (root / "re/automation").rglob("*.py")
            if "__pycache__" not in path.parts
        ]
        paths.append(root / "re/automation/FeatureRecipeSpecs.json")
    elif stage == "native_validator":
        paths = []
        pending = ["CaptureTools.Catalogue.SolidWorks.VerifySolid"]
        seen = set()
        while pending:
            module = pending.pop()
            if module in seen:
                continue
            seen.add(module)
            path = root / "re/automation" / Path(*module.split(".")).with_suffix(".py")
            if not path.is_file():
                continue
            paths.append(path)
            for node in ast.walk(ast.parse(path.read_bytes())):
                if isinstance(node, ast.ImportFrom) and node.module:
                    pending.append(node.module)
                elif isinstance(node, ast.Import):
                    pending.extend(entry.name for entry in node.names)
        paths.extend(
            root / name
            for name in (
                "re/automation/FeatureRecipeSpecs.json",
                "re/automation/PairSpecs.json",
                "re/solidworks/examples/.SLDPRT/example.SLDPRT",
            )
        )
    else:
        raise ValueError("unsupported research cache stage")
    paths.append(Path(__file__))
    manifest = []
    for path in sorted(set(paths)):
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(root):
            raise ValueError("research fingerprint source escapes its checkout")
        manifest.append(
            {
                "path": path.relative_to(root).as_posix(),
                "sha256": sha256(path.read_bytes()).hexdigest(),
            }
        )
    return {
        "schema": 1,
        "stage": stage,
        "runtime": sys.version,
        "source_sha256": digest(manifest),
        "files": manifest,
    }
