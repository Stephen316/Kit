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
                    configuration="Default", rotation=[1,0,0,0,1,0,0,0,1], scale=1,
                    position_mm=[0, 0, 0],
                ),
                dict(
                    parameter="second_component",
                    sha256=pins["extrude-midplane"],
                    configuration="Default", rotation=[1,0,0,0,1,0,0,0,1], scale=1,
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
    def measurement(edit=None):
        value=observation(kind,pins,edit)
        if case["recipe"]=="assembly-component-state":
            initial=case["parameters"]["fixed"]["value"]
            value["components"][0]["fixed"]=True
            value["components"][1]["fixed"]=not initial if edit=="fixed" else initial
            value["components"][1]["position_mm"][0]=case["parameters"]["offset_mm"]
        return value
    base = measurement()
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
        changed = measurement(name)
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
    if case["document_kind"] == "assembly":
        for key, value in (("configuration", "Other"), ("configuration", ""),
                           ("rotation", [0,-1,0,1,0,0,0,0,1]), ("scale", 2)):
            changed = json.loads(json.dumps(observed))
            changed["fresh_reopen"]["measurements"]["components"][0][key] = value
            try:
                CheckSolidReads(case, changed)
            except ValueError:
                continue
            raise AssertionError(key)
        print("assembly configuration and transform refusals", 4)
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

        state_inputs=[dict(recipe="assembly-component-state",parameters=dict(fixed=flag,offset_mm=x))
                      for flag,x in [(True,-80),(False,50)]]
        state_sources={k:v for k,v in sources.items() if k[0]!="extrude-thin"}
        states=PrepareBatch(state_inputs, root/"states", PrerequisiteFiles=state_sources)
        for cfg in states["cases"]:
            readings=readback(cfg)
            assert len(CheckSolidReads(cfg,readings))==3
            for point in ("baseline","edited","restored","reopened"):
                changed=json.loads(json.dumps(readings))
                if point=="baseline": target=changed["baseline"]
                elif point=="reopened": target=changed["reopened_files"][changed["edits"][0]["saved_file"]]
                else: target=changed["edits"][0][point]
                item=target["components"][1]
                item["fixed"]=not item["fixed"]
                refused(lambda:CheckSolidReads(cfg,changed))
        print("assembly state controls",len(states["cases"]))
        from CaptureTools.Catalogue.SolidWorks.DocumentStages import NextDocumentBatch

        stage = NextDocumentBatch(docs, [])
        assert stage["state"] == "ready" and len(stage["cases"]) == 3 and not stage["sources"]
        first = PrepareBatch(stage["cases"], root / "parts")
        reports = []
        for case in first["cases"]:
            source = sources[(case["recipe"], digest(case)[:16])]
            reports.append(dict(case=case, verification_mode="fresh_process", application="solidworks",
                                archives=[dict(file=source.name, path=str(source), sha256=sha(source.read_bytes()))]))
        assert NextDocumentBatch(docs, [], limit=1)["cases"] == stage["cases"][:1]
        assert NextDocumentBatch(docs, reports[:1])["cases"] == stage["cases"][1:]
        second = NextDocumentBatch(docs, reports)
        assert second == NextDocumentBatch(docs[::-1], reports[::-1])
        assert len(second["cases"]) == 2 and len(second["sources"]) == 3
        prepared = PrepareBatch(second["cases"], root / "documents", PrerequisiteFiles=second["sources"])
        complete = reports + [
            dict(case=c, verification_mode="fresh_process", application="solidworks",
                 measurements={"configured_case": configured})
            for c, configured in zip(second["cases"], prepared["cases"], strict=True)
        ]
        refused(lambda: NextDocumentBatch(docs, reports + [
            dict(complete[-1], measurements=complete[-2]["measurements"])
        ]))
        assert NextDocumentBatch(docs, complete)["state"] == "drained"
        rejected = [dict(case=r["case"], native_rejection="held")
                    if r["case"]["recipe"] == "extrude-thin" else r for r in reports]
        partial = NextDocumentBatch(docs, rejected)
        assert [c["document_kind"] for c in partial["cases"]] == ["drawing"]
        assert NextDocumentBatch(docs, rejected + [complete[-1]])["state"] == "held"
        refused(lambda: NextDocumentBatch(docs, reports * 2))
        refused(lambda: NextDocumentBatch(docs, complete[-1:]))
        refused(lambda: NextDocumentBatch(docs, [dict(reports[0], verification_mode="document_reopen")]))
        refused(lambda: NextDocumentBatch(docs, reports, limit=0))
        changed = dict(second["sources"])
        key = next(iter(changed))
        changed[key] = dict(changed[key], sha256="0" * 64)
        refused(lambda: PrepareBatch(second["cases"], root / "stale", PrerequisiteFiles=changed))
        assert not (root / "stale").exists()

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
