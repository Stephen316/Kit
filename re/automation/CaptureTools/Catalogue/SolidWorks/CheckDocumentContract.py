# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import sys, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaptureTools.Catalogue.SolidWorks.PrepareBatch import PrepareBatch
from Records import digest
import tempfile, hashlib

from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads


def sha(data):
    return hashlib.sha256(data).hexdigest()


def observation(kind, pins, edit=None):
    if kind == "assembly":
        return dict(
            document_kind=kind,
            components=[
                dict(
                    parameter="first_component",
                    sha256=pins["extrude-thin" if edit == "first_component" else "P03"],
                    position_mm=[0, 0, 0],
                ),
                dict(
                    parameter="second_component",
                    sha256=pins["extrude-midplane"],
                    position_mm=[60 if edit == "offset_mm" else 50, 0, 0],
                ),
            ],
        )
    first = edit == "orientation"
    source = pins["extrude-midplane" if edit == "model" else "P03"]
    poses = [
        [0.08, 0.12],
        [0.08, 0.19 if first else 0.05],
        [0.02 if first else 0.19, 0.12],
    ]
    return dict(
        document_kind=kind,
        sheets=[
            dict(
                name="Sheet2" if edit == "sheet_name" else "Sheet1",
                width_m=0.297,
                height_m=0.210,
                scale=2 if edit == "scale" else 1,
                projection="first_angle" if first else "third_angle",
                show_hidden=edit == "show_hidden",
                views=[
                    dict(
                        name=name,
                        orientation=name.lower(),
                        sha256=source,
                        position_m=pos,
                    )
                    for name, pos in zip(["Front", "Top", "Right"], poses, strict=True)
                ],
            )
        ],
    )


def readback(case):
    kind = case["document_kind"]
    pins = {v["recipe"]: v["sha256"] for v in case["prerequisites"]}
    base = observation(kind, pins)
    clean = dict(errors=0, warnings=0)
    prefix = case["recipe"] + "-solidworks-"
    suffix = ".SLDASM" if kind == "assembly" else ".SLDDRW"
    roster = {
        prefix + "baseline-" + n + suffix: dict(**base, open_status=clean) for n in "ab"
    }
    edits = []
    for edit in case["options"]["program"]["edits"]:
        name = edit["parameter"]
        file = prefix + "edit-" + name + "-changed" + suffix
        changed = observation(kind, pins, name)
        edits.append(
            dict(
                parameter=name,
                value=edit["value"],
                edited=changed,
                restored=base,
                saved_file=file,
            )
        )
        roster[file] = dict(**changed, open_status=clean)
    return dict(
        baseline=base,
        fresh_reopen=dict(open_status=clean, measurements=base),
        unchanged_rebuild=base,
        edits=edits,
        variants=[],
        reopened_files=roster,
    )


def verify(case):
    observed = readback(case)
    files = CheckSolidReads(case, observed)
    assert files == set(observed["reopened_files"])
    for index in range(8):
        changed = json.loads(json.dumps(observed))
        row = changed["edits"][0]
        if index == 0:
            changed["edits"].pop()
        if index == 1:
            changed["edits"].append(row)
        if index == 2:
            row["restored"] = row["edited"]
        if index == 3:
            row["value"] = False
        if index == 4:
            changed["reopened_files"].pop(row["saved_file"])
        if index == 5:
            changed["reopened_files"][row["saved_file"]]["open_status"]["warnings"] = 1
        if index == 6:
            measured = changed["reopened_files"][row["saved_file"]]
            item = (
                measured["components"][0]
                if "components" in measured
                else measured["sheets"][0]["views"][0]
            )
            item["sha256"] = "0" * 64
        if index == 7:
            if "sheets" in changed["baseline"]:
                changed["baseline"]["sheets"][0]["views"][1]["position_m"][1] = 0.9
            else:
                changed["baseline"]["components"][1]["position_mm"][0] = 40
        try:
            CheckSolidReads(case, changed)
        except ValueError:
            continue
        raise AssertionError((index, case["recipe"]))
    print(case["recipe"], len(files), "archive checks and 8 refusals")


if __name__ == "__main__":
    docs = [{"recipe": name + "-demonstrator"} for name in ["assembly", "drawing"]]
    with tempfile.TemporaryDirectory(prefix="sw-doc-") as tmp:
        root = Path(tmp)
        sources = {}
        for doc in docs:
            for dep in ValidateSolid(doc)["prerequisites"]:
                recipe = dep["recipe"]
                case = ValidateSolid({"recipe": recipe})
                identity = (recipe, dep["case"])
                assert digest(case)[:16] == identity[1]
                if identity in sources:
                    continue
                cfg = json.dumps(case, sort_keys=True).encode()
                content = ("offline synthetic input " + recipe).encode()
                target = root / recipe / recipe
                target.mkdir(parents=True)
                source = target / (recipe + "-solidworks-baseline-a.SLDPRT")
                source.write_bytes(content)
                (target.parent / "ConfiguredCase.json").write_bytes(cfg)
                row = dict(
                    file=source.name,
                    size_bytes=len(content),
                    sha256=sha(content),
                    save_errors=0,
                    save_warnings=0,
                )
                (target / "receipt.json").write_text(
                    json.dumps(
                        dict(
                            recipe_id=recipe,
                            errors=0,
                            configuration_sha256=sha(cfg),
                            native_files=[row],
                        )
                    )
                )
                sources[identity] = source
        inputs = docs + [dict(recipe=k[0]) for k in sources]
        batch = PrepareBatch(inputs, root / "batch", PrerequisiteFiles=sources)
        paths = [
            Path(x["configuration"])
            for x in json.loads(batch["manifest"].read_bytes())["cases"]
        ]
        configs = [json.loads(path.read_bytes()) for path in paths]
        print([c["recipe"] for c in configs])
        for config in configs:
            for row in config.get("prerequisites", []):
                assert sha((root / "batch" / row["file"]).read_bytes()) == row["sha256"]
        from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifyPrerequisites

        assert [x["document_kind"] for x in configs[-2:]] == ["assembly", "drawing"]
        for v in configs:
            VerifyPrerequisites(v, root / "batch")

        def refused(fn):
            try:
                fn()
            except ValueError:
                return
            raise AssertionError("unexpected acceptance")

        for config in configs[-2:]:
            verify(config)
        for config in configs[-2:]:
            entry = config["prerequisites"][0]
            original = root / "batch" / entry["file"]
            variant = original.with_name(entry["recipe"] + "-solidworks-edit-width-changed.SLDPRT")
            variant.write_bytes(original.read_bytes())
            altered = {**entry, "file": variant.relative_to(root / "batch").as_posix()}
            refused(lambda: VerifyPrerequisites({**config, "prerequisites": [altered]}, root / "batch"))
        copied = root / "batch" / configs[-1]["prerequisites"][0]["file"]
        copied.write_bytes(b"changed")
        refused(lambda: VerifyPrerequisites(configs[-1], root / "batch"))
        refused(lambda: PrepareBatch(inputs, root / "missing", PrerequisiteFiles={}))
        swapped = dict(sources)
        swapped[next(iter(swapped))] = list(sources.values())[1]
        refused(lambda: PrepareBatch(inputs, root / "swap", PrerequisiteFiles=swapped))
        key = next(iter(sources))
        baseline = sources[key]
        receipt = baseline.parent / "receipt.json"
        evidence = json.loads(receipt.read_bytes())
        alternate = baseline.with_name(key[0] + "-solidworks-baseline-b.SLDPRT")
        edited = baseline.with_name(key[0] + "-solidworks-edit-width-changed.SLDPRT")
        for path in (alternate, edited):
            data = path.name.encode()
            path.write_bytes(data)
            evidence["native_files"].append(
                dict(file=path.name, size_bytes=len(data), sha256=sha(data),
                     save_errors=0, save_warnings=0)
            )
        receipt.write_text(json.dumps(evidence))
        PrepareBatch(inputs, root / "alternate", PrerequisiteFiles={**sources, key: alternate})
        refused(lambda: PrepareBatch(inputs, root / "edited", PrerequisiteFiles={**sources, key: edited}))
        assert not (root / "edited").exists()
        next(iter(sources.values())).write_bytes(b"changed")
        refused(
            lambda: PrepareBatch(inputs, root / "tampered", PrerequisiteFiles=sources)
        )
        assert not any((root / k).exists() for k in ["missing", "swap", "tampered"])
