from pathlib import Path
import re

from Investigator.Storage import digest, read
from Records import digest as record_digest


def bind_catalogue(catalogue, store):
    catalogue, store = catalogue.resolve(strict=True), store.resolve(strict=True)
    plan = catalogue.parent / "AuthoringPlan.json"
    binding = {"report": str(catalogue), "sha256": digest(catalogue.read_bytes()), "store": str(store)}
    if not plan.is_file():
        if not re.fullmatch(r"CatalogueChunk[0-9]{6}\.json", catalogue.name) or store != catalogue.parent / "Catalogue/Store":
            raise ValueError("catalogue has no adjacent plan or authenticated programme layout")
        plan = store.parent / "AuthoringPlan.json"
        paths = {"programme_plan": catalogue.parent / "ProgrammeCataloguePlan.json",
                 "authoring_run": store.parent / "AuthoringRun.json",
                 "chunk_receipt": catalogue.with_name(catalogue.stem + "Receipt.json")}
        binding["run_binding"] = {key: {"path": str(path), "sha256": digest(path.read_bytes())} for key, path in paths.items()}
    binding.update(plan=str(plan), plan_sha256=digest(plan.read_bytes()))
    validate_catalogue(binding)
    return binding


def validate_catalogue(binding):
    catalogue = Path(binding["report"])
    plan_path = Path(binding.get("plan", catalogue.parent / "AuthoringPlan.json"))
    if digest(catalogue.read_bytes()) != binding["sha256"] or digest(plan_path.read_bytes()) != binding["plan_sha256"]:
        raise ValueError("catalogue or authoring plan changed")
    report, plan = read(catalogue), read(plan_path)
    if report["plan_sha256"] != plan["inputs_sha256"]:
        raise ValueError("capture result and authoring plan disagree")
    if "run_binding" in binding:
        run = binding["run_binding"]
        expected = {"programme_plan": catalogue.parent / "ProgrammeCataloguePlan.json",
                    "authoring_run": catalogue.parent / "Catalogue/AuthoringRun.json",
                    "chunk_receipt": catalogue.with_name(catalogue.stem + "Receipt.json")}
        if set(run) != set(expected) or plan_path != catalogue.parent / "Catalogue/AuthoringPlan.json" or Path(binding["store"]) != catalogue.parent / "Catalogue/Store":
            raise ValueError("programme evidence binding changed its canonical layout")
        for key, path in expected.items():
            if Path(run[key]["path"]) != path or digest(path.read_bytes()) != run[key]["sha256"]:
                raise ValueError("programme evidence custody changed")
        programme, author, receipt = (read(expected[key]) for key in ("programme_plan", "authoring_run", "chunk_receipt"))
        if (receipt["plan_sha256"] != digest(expected["programme_plan"].read_bytes())
                or receipt["catalogue_result"] != catalogue.name or receipt["catalogue_result_sha256"] != binding["sha256"]
                or author["plan_sha256"] != record_digest(plan) or programme["source_revision"] != plan["source_revision"]):
            raise ValueError("sealed programme receipt does not authenticate its native plan")
    return report, plan
