"""Replay a reserved projection cohort against independently pinned owner evidence."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from tempfile import TemporaryDirectory
from pathlib import Path
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
from ExposureStore import ExposureStore
from ParentContrasts import bind_training, check_training, design_record, projection_build, projection_review, replay_case, score_pairs, rule_pins
from RegistryQualification import Clean, Digest, Load, Require, WriteNew
from ScalarExposure import CheckHistory, Checkpoint


def exclusions(path, pin, training=None):
    path = path.absolute()
    if training is not None:
        Require(path.resolve(strict=True) == path and path.parents[2] == Path(training["registry"]),
                "training registry differs from reservation")
    catalogue = Load(path, pin)
    Require(path.parent.parent.name == "Scalars" and catalogue.get("exposure_checkpoint"),
            "expected sealed registry catalogue")
    CheckHistory(path, catalogue)
    database = path.parents[2] / "ScalarExposure.sqlite3"
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.execute("BEGIN")
        Require(Checkpoint(db) == catalogue["exposure_checkpoint"], "exposure snapshot changed")
        if training is not None:
            Require(catalogue["exposure_checkpoint"] == training["checkpoint"],
                    "training history changed since reservation")
        seen = {row[0] for row in db.execute("SELECT digest FROM sources")}
    Require(seen == set(catalogue["exposed_sources"]), "catalogue differs from exposure ledger")
    CheckHistory(path, catalogue)
    return seen


def verify(capture, name, item, program_pin):
    folder = Path(item["case_directory"])
    Require(folder.is_absolute() and folder.resolve(strict=True) == folder, "redirected native case")
    configured = Load(folder / "ConfiguredCase.json", item["configuration_sha256"])
    code = (
        "import json,sys;sys.path.insert(0,sys.argv[1]);"
        "from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid;"
        "print(json.dumps(VerifySolid(dict(recipe=sys.argv[2],parameters={}),sys.argv[3])))"
    )
    report = json.loads(subprocess.check_output(
        [sys.executable, "-IB", "-c", code, str(capture / "re/automation"), name, str(folder)],
        cwd=capture, timeout=120))
    Require(Digest(report) == item["verified_digest"] and report["verification_mode"] == "fresh_process"
            and report["configuration_sha256"] == item["configuration_sha256"]
            and Digest(configured) == Digest(report["case"]) and configured["recipe"] == name,
            "verified custody differs from owner evidence")
    program = configured["options"]["program"].copy()
    Require(program.pop("recipe_sha256") == report["measurements"]["written_recipe_sha256"]
            and program.pop("edits") == [] and program.pop("variants") == [] and Digest(program) == program_pin,
            "captured program differs from reservation")
    files = {f"{name}-solidworks-baseline-{suffix}.SLDPRT" for suffix in ("a", "b")}
    Require(len(report["archives"]) == 2 and files == set(report["measurements"]["observations"]["reopened_files"])
            == {r["file"] for r in report["archives"]}, "expected both repeat saves")
    from CaptureTools.Catalogue.SolidWorks.CheckFeatureInsert import CheckProjectionLifecycle
    CheckProjectionLifecycle(program["operation"], report["measurements"]["observations"], required=True)
    sources = {}
    for row in report["archives"]:
        path = folder / name / row["file"]
        Require(path.resolve(strict=True) == path == Path(row["path"]), "redirected archive")
        data = path.read_bytes()
        Require(sha256(data).hexdigest() == row["sha256"] and len(data) == row["size_bytes"], "changed save")
        sources[row["file"]] = data
    return report, sources


def identities(sources, seen):
    from convert.adapters.solidworks.Container.Container import SldprtArchive

    tokens = set()
    for data in sources:
        pin = sha256(data).hexdigest()
        Require(pin not in seen, "archive exposed to training")
        resolved = SldprtArchive.from_bytes(data).require("Contents/Config-0-ResolvedFeatures")
        pair = {"archive:" + pin, "resolved:" + sha256(resolved).hexdigest()}
        Require(resolved and tokens.isdisjoint(pair), "duplicate archive or resolved stream")
        tokens.update(pair)
    return sorted(tokens)


def check_conflicts(store, tokens, baseline):
    for token in tokens:
        Require(not store.db.execute("SELECT 1 FROM exposure WHERE token=? AND owner<>?",
                                     (token, baseline)).fetchone(), "archive or resolved stream already used")


def claim_cohort(store, baseline, owner, tokens):
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        check_conflicts(store, tokens, baseline)
        store.db.execute("INSERT OR IGNORE INTO exposure VALUES ('projection-cohort', ?, ?)", (baseline, owner))
        Require(store.db.execute("SELECT owner FROM exposure WHERE worker='projection-cohort' AND token=?",
                                 (baseline,)).fetchone() == (owner,),
                "different owner evidence already bound to this reservation")
        store.db.executemany("INSERT OR IGNORE INTO exposure VALUES ('projection', ?, ?)",
                             [(token, baseline) for token in tokens])
        store.CheckOwner("projection", tokens, baseline)


def publish_score(path, report, store, tokens, verify):
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent, prefix=".projection-") as folder:
        staged = Path(folder) / "score.json"
        WriteNew(staged, report)
        with store.db:
            store.db.execute("BEGIN IMMEDIATE")
            check_conflicts(store, tokens, report["baseline"])
            verify()
            os.link(staged, path)


def replay_originals(record, reader):
    training = record["training"]
    fresh = bind_training(record, reader, Path(training["store"]))
    Require(Digest(fresh) == Digest(training), "original projection replay differs from reservation")
    originals = fresh["originals"]
    return dict(status="matched_frozen_controls", scope="exposed_projection_inputs",
                training_sha256=Digest(fresh), saves=len(originals),
                recipes=len({row["case"] for row in originals.values()}),
                recovered_input_lists=sum(len(row["recovered"]) for row in originals.values()),
                preserved_input_lists=sum(len(row["preserved"]) for row in originals.values()))


def check_original_pins(training):
    Load(Path(training["catalogue"]), training["catalogue_sha256"])
    for location, pin in training["manifests"].items():
        manifest = Path(location)
        reports = Load(manifest, pin)["reports"]
        for name, report_pin in reports.items():
            root = manifest.parent / name
            report = Load(root / "structure.json", report_pin)
            for row in report["archives"]:
                file = root / row["file"]
                Require(file.resolve(strict=True) == file and sha256(file.read_bytes()).hexdigest() == row["sha256"],
                        "original projection archive changed")


def score(args, store):
    owner = Load(args.owner, args.owner_sha256)
    Require(set(owner) == {"admission", "completion"}, "expected the pinned admission and controller completion")
    admission = owner["admission"]
    baseline = admission["baseline"]
    frozen = store.Frozen(baseline)
    record, designs = design_record(args.designs, frozen)
    from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import descriptor
    recipes = Load(args.designs, record["designs_sha256"])["recipes"]
    recipe_pins = {row["id"]: descriptor(row)["written_recipe_sha256"] for row in recipes}
    Require(record == frozen, "frozen projection roster differs")
    store.CheckOwner("projection", designs, baseline)
    reader = args.reader.resolve(strict=True)
    capture = args.capture.resolve(strict=True)
    Clean(reader, frozen["reader_revision"])
    Clean(capture, admission["capture_revision"])
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "unexpected reader")
    check_training(store, record)
    seen = exclusions(args.catalogue, args.catalogue_sha256, record["training"])
    from ProjectionCustody import read_cohort, completed
    from Records import digest
    cohort, job, source_pin = read_cohort(owner, capture, record, recipes, store, verify, identities)
    build = projection_build(report["measurements"]["exact_application_build"] for report, _ in cohort.values())
    Require(build == record["training"]["application_build"], "projection build differs from training")
    Require(all(report["measurements"]["written_recipe_sha256"] == recipe_pins[name]
                for name, (report, _) in cohort.items()), "written recipe differs from reserved design")
    tokens = identities((raw for _, saves in cohort.values() for raw in saves.values()), seen)
    claim_cohort(store, baseline, args.owner_sha256, tokens)
    cases = {}
    for name, (report, saves) in cohort.items():
        cases[name] = dict(inputs=report["case"], archives={k: sha256(v).hexdigest() for k, v in saves.items()},
                           **replay_case(name, report, saves))
    results = score_pairs(cases, record["pairs"])
    review = projection_review(cases, results)
    Require(review["candidate_rules"]["archive_scopes"] == record["training"]["archive_scopes"],
            "projection archive version differs from training")
    regression = replay_originals(record, reader)
    Clean(reader, record["reader_revision"])
    Clean(capture, admission["capture_revision"])
    Require(exclusions(args.catalogue, args.catalogue_sha256, record["training"]) == seen,
            "training history changed")

    def verify_publication():
        from StageProjection import projection_sources
        Require(digest(projection_sources(capture, admission["capture_revision"], record)) == source_pin,
                "capture sources changed during scoring")
        Require(all(record[k] == v for k, v in rule_pins().items()), "scoring sources changed")
        check_training(store, record)
        check_original_pins(record["training"])
        store.CheckOwner("projection-cohort", [baseline], args.owner_sha256)
        store.CheckOwner("projection", designs + tokens, baseline)
        completed(Path(admission["run"]) / "Store", owner["completion"], job)
        store.CheckOwner("projection-job", [baseline], digest(job))

    report = dict(source_pins=source_pin, completion=owner["completion"], scope="reserved_comparison", publication=False,
                  native_acceptance="not_established", owner_sha256=args.owner_sha256,
                  catalogue_sha256=args.catalogue_sha256, baseline=baseline, frozen=frozen,
                  cases=cases, pair_scores=results, projection_review=review, original_replay=regression)
    publish_score(args.output, report, store, tokens, verify_publication)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("owner", "designs", "reader", "capture", "catalogue", "store", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--owner-sha256", required=True)
    parser.add_argument("--catalogue-sha256", required=True)
    args = parser.parse_args()
    database = args.store.absolute() / "Exposure.sqlite3"
    Require(database.is_file() and database.resolve(strict=True) == database and not args.output.exists()
            and not args.output.is_symlink() and args.output.resolve().parent != database.parent,
            "expected existing reservation store and unused external output")
    with closing(ExposureStore(database)) as store:
        score(args, store)


if __name__ == "__main__":
    main()
