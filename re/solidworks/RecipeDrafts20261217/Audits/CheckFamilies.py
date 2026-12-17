from pathlib import Path
from hashlib import sha256
import json

Root = Path(__file__).resolve().parent
Catalogue = Root.parents[1] / "PlannerCatalog/Sources/FeaturePlan.json"
Revision = "218701b09e38ac8832d59273a0183dc17b3a5c55"


def Unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def Read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=Unique)


def Index(rows):
    if isinstance(rows, dict):
        return rows
    return Unique([(row["id"], row) for row in rows])


def Inventory():
    digest = sha256(Catalogue.read_bytes()).hexdigest()
    catalogue = Read(Catalogue)
    families = Unique([(f["id"], Index(f["subfeatures"])) for f in catalogue["families"]])
    scopes = Unique([(key, family) for family, ids in families.items() for key in ids])
    if len(scopes) != 585 or len(families) != 68:
        raise ValueError("unexpected catalogue roster")
    results = {}
    files = {}

    def pinned(path):
        data = Read(path)
        meta = data["_meta"]
        if meta["inspected_revision"] != Revision or meta["catalogue_sha256"] != digest:
            raise ValueError(f"source mismatch in {path.name}")
        files[path.relative_to(Root).as_posix()] = sha256(path.read_bytes()).hexdigest()
        return data

    def add(evidence, implementation, expected):
        entries = Index(evidence["subfeatures"])
        readers = Index(implementation["subfeatures"])
        if set(entries) != expected or set(readers) != expected or results.keys() & expected:
            raise ValueError("incomplete or overlapping family audit")
        for key in sorted(expected):
            rows = entries[key]
            if isinstance(rows, dict):
                rows = rows["evidence"]
            if not isinstance(rows, list) or not isinstance(readers[key], dict):
                raise ValueError(f"invalid audit for {key}")
            results[key] = {"citations": len(rows), "blocking_records": []}

    first = ("document", "properties", "configuration", "tables", "state", "drawing")
    add(pinned(Root / "evidence-index.json"), pinned(Root / "implementation-audit.json"),
        {k for k, f in scopes.items() if f.removeprefix("family:") in first})
    unassigned = pinned(Root / "unresolved-fields.json")["records"]
    directory = Root / "Families"
    names = ("sheetbase", "sheetcorner", "sheetflange", "sheetflatten", "sketchedit", "sketchpattern")
    for slug in sorted(names):
        family = "family:" + slug
        expected = set(families[family])
        parts = {}
        for role in ("evidence", "implementation", "unresolved"):
            part = pinned(directory / f"{slug}.{role}.json")
            if part["_meta"]["family"] != family:
                raise ValueError(f"wrong family for {slug}.{role}")
            parts[role] = part
        add(parts["evidence"], parts["implementation"], expected)
        for index, row in enumerate(parts["unresolved"]["records"]):
            ids = row["blocking_subfeature_ids"]
            if not ids or not set(ids) <= expected or len(set(ids)) != len(ids):
                raise ValueError(f"invalid blocker in {slug} record {index}")
            if row["stage"] not in ("decode", "write", "verify"):
                raise ValueError("unknown blocker stage")
            for key in ids:
                results[key]["blocking_records"].append({"index": index, "stage": row["stage"]})
    return {"inspected_revision": Revision, "catalogue_sha256": digest,
            "audit_sha256": files, "indexed": results,
            "unassigned_legacy_records": len(unassigned),
            "unaudited": sorted(scopes.keys() - results.keys()),
            "native_acceptance": "not_established"}


if __name__ == "__main__":
    print(json.dumps(Inventory(), sort_keys=True, indent=2))
