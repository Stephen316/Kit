import argparse
import hashlib
import json
import os
import ntpath
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import replace
from functools import partial
from pathlib import Path, PurePosixPath

from Corpus import git, open_blob_batch, read_pinned_blob, read_tree
from ReaderEvidence import reader_evidence


def load_manifest(manifest_path):
    with manifest_path.open("rb") as source:
        manifest_bytes = source.read(32 * 1024 * 1024 + 1)
    if len(manifest_bytes) > 32 * 1024 * 1024:
        raise ValueError("manifest exceeds 32 MiB")
    manifest = json.loads(manifest_bytes)
    if not isinstance(manifest, dict) or manifest.get("manifest_version") != 1:
        raise ValueError("unsupported corpus manifest")
    if not isinstance(manifest.get("assets"), list) or len(manifest["assets"]) > 10000 or any(not isinstance(asset, dict) for asset in manifest["assets"]):
        raise ValueError("manifest assets must contain at most 10000 records")
    return manifest, manifest_bytes


def pinned_asset(manifest, entries, asset_path):
    if not 1 <= len(asset_path) <= 4096 or PurePosixPath(asset_path).is_absolute() or ".." in PurePosixPath(asset_path).parts:
        raise ValueError("asset must be a bounded repository-relative path")
    matches = [asset for asset in manifest["assets"] if asset["path"] == asset_path]
    if len(matches) != 1:
        raise ValueError("asset must occur exactly once in the manifest")
    asset = matches[0]
    if (asset.get("kind") != "native" or asset.get("format") not in ("sldprt", "sldasm")
            or Path(asset_path).suffix.casefold() != "." + asset["format"]):
        raise ValueError("this reader accepts pinned SLDPRT parts and SLDASM assemblies only")
    if not re.fullmatch(r"[0-9a-f]{40}", asset["git_blob"]) or entries.get(asset_path) != asset["git_blob"]:
        raise ValueError("asset blob does not match its pinned revision/path")
    return asset


def source_digests(root):
    top = os.path.join(root, "src")
    paths = []
    for directory, directories, names in os.walk(top):
        relative = "src" + directory[len(top):]
        paths.extend(os.path.join(relative, name) for name in directories + names if os.path.normcase(name).endswith(".py"))
    digests = {}
    for path in sorted(paths, key=lambda path: os.path.normcase(path).split(os.sep)):
        with open(os.path.join(root, path), "rb", buffering=0) as handle:
            digests[path] = hashlib.sha256(handle.read()).hexdigest()
    return digests


def reader_state(root, *, resident=False, inference=False):
    tool_names = ("SolidworksReader.py", "ReaderEvidence.py", "Corpus.py", "Evidence.py")
    if resident:
        tool_names += ("SolidworksReadSession.py",)
    tools = {
        name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
        for name in tool_names
    }
    if resident:
        tools.update({
            "sdk-data:" + path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((root / "src").rglob("*.json"))
        })
    if inference:
        tools.update({
            "inference:" + path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((root / "re/automation").rglob("*.py"))
        })
    return (
        source_digests(root),
        tools,
        git(root, "rev-parse", "HEAD").decode().strip(),
    )


def write_private(path, payload):
    with path.open("xb") as target:
        os.chmod(target.name, 0o600)
        target.write(payload)
        target.flush()
        os.fsync(target.fileno())


def load_reader(root):
    sys.path.insert(0, str(root / "src"))
    from convert.adapters.base import ReadOptions
    from convert.adapters.solidworks.Core.Adapter import ReadSldprt, SldprtAdapter, SemanticShaTwo, KSourceSemanticShaTwoFive
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Container.Format import KitDocStream
    from interchange.Core.Common import FreezeMapping
    from interchange.document.Models.DocumentModel import CadDocument

    def read(content, asset_path, *, configuration, siblings=None):
        archive = SldprtArchive.from_bytes(content, asset_path)
        if archive.get(KitDocStream) is not None:
            raise ValueError("embedded Kit documents are not independent native reader evidence")
        if siblings is None:
            document = ReadSldprt(content, Config=configuration)
        else:
            folder, labels, pins = siblings
            document = SldprtAdapter().read(content, ReadOptions(configuration=configuration, strict=True,
                values={"component_search_root": str(folder), "resolve_components": True, "discover_companions": False}))
        if (document.assembly is not None) != (Path(asset_path).suffix.casefold() == ".sldasm"):
            raise ValueError("native document type differs from the pinned asset")

        if siblings is not None:
            encoded = document.to_json(indent=None).encode("utf-8")
            original = encoded
            for path, logical in labels.items():
                for ascii_only in (True, False):
                    physical = json.dumps(str(path), ensure_ascii=ascii_only)[1:-1].encode()
                    canonical = json.dumps(logical, ensure_ascii=ascii_only)[1:-1].encode()
                    encoded = encoded.replace(physical, canonical)
            if json.dumps(str(folder))[1:-1].encode() in encoded:
                raise ValueError("temporary dependency location escaped assembly read")
            document = CadDocument.from_json(encoded.decode("utf-8"))

            def qualify(value, *, linked=False):
                if linked:
                    source = pins.get(value.source.path)
                    if source is None or value.source.sha256 != source["sha256"]:
                        raise ValueError("linked component differs from its pinned source")
                assembly = value.assembly
                if assembly is not None:
                    assembly = replace(assembly, documents=tuple(
                        replace(item, document=qualify(item.document, linked=True))
                        for item in assembly.documents
                    ))
                    documents = {item.id: item.document for item in assembly.documents}
                    for definition in assembly.definitions:
                        if not definition.document_id:
                            continue
                        child = documents[definition.document_id]
                        if (definition.source_path != child.source.path
                                or definition.source_sha256 != child.source.sha256
                                or definition.source_format_id != child.source.format_id):
                            raise ValueError("assembly definition differs from its pinned component")
                        if definition.configuration_name and not any(
                            config.active and config.name == definition.configuration_name
                            for config in child.configurations
                        ):
                            raise ValueError("pinned component configuration differs from its assembly reference")
                value = replace(value, assembly=assembly, metadata=FreezeMapping({
                    **value.metadata, "kit.research_read_status": "unqualified",
                }))
                return replace(value, metadata=FreezeMapping({
                    **value.metadata, KSourceSemanticShaTwoFive: SemanticShaTwo(value),
                }))

            document = qualify(document)
            del original, encoded
        document = replace(
            document,
            metadata=FreezeMapping({**document.metadata, "kit.research_read_status": "unqualified"}),
        )
        document.assert_valid()
        encoded = document.to_json(indent=None).encode("utf-8")
        limit = 256 if siblings is not None else 64
        if len(encoded) > limit * 1024 * 1024:
            raise ValueError(f"neutral artifact exceeds {limit} MiB")
        rebuilt = CadDocument.from_json(encoded.decode("utf-8"))
        rebuilt.assert_valid()
        if rebuilt.to_json(indent=None).encode("utf-8") != encoded:
            raise ValueError("neutral serialization changed after typed reconstruction")
        return archive, encoded

    return read


def prepare_reader(root, configuration):
    return partial(load_reader(root), configuration=configuration)


def assembly_sources(manifest, entries, process, asset, folder):
    parent = PurePosixPath(asset["path"]).parent
    labels, names, sources = {}, set(), []
    total = 0
    for item in manifest["assets"]:
        path = PurePosixPath(item["path"])
        if path.parent != parent or path.suffix.casefold() not in (".sldasm", ".sldprt") or item == asset:
            continue
        sibling = pinned_asset(manifest, entries, item["path"])
        name = path.name
        if (not name or name.casefold() in names or any(c in name for c in r":\/")
                or name.endswith((" ", ".")) or ntpath.isreserved(name)):
            raise ValueError("unsafe or ambiguous assembly sibling")
        names.add(name.casefold())
        total += sibling["size_bytes"]
        if total > 1024**3 or len(names) > 256:
            raise ValueError("assembly sibling set exceeds its limit")
        target = folder / name
        write_private(target, read_pinned_blob(process, sibling))
        labels[target.resolve()] = sibling["path"]
        sources.append(sibling)
    return (folder, labels, {source["path"]: source for source in sources}), sources


def native_evidence(encoded, assembly):
    document = json.loads(encoded)
    if not assembly:
        return reader_evidence(document)
    mesh_arrays = []
    linked_sources = []
    pending = [(document, "", None)]
    while pending:
        value, prefix, link = pending.pop()
        if link is not None:
            payload = json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
            link["document_sha256"] = hashlib.sha256(payload).hexdigest()
            link["digest_serialization"] = "compact_sorted_json_ensure_ascii"
        for index, mesh in enumerate(value["meshes"]["$tuple"]):
            for key in ("vertices", "triangles", "normals"):
                array = mesh.pop(key)
                payload = json.dumps(array, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
                mesh_arrays.append(dict(path=f"{prefix}/meshes/$tuple/{index}/{key}", sha256=hashlib.sha256(payload).hexdigest(),
                                        count=len(array["$tuple"])))
        if value["assembly"] is not None:
            for index, item in enumerate(value["assembly"]["documents"]["$tuple"]):
                path = f"{prefix}/assembly/documents/$tuple/{index}/document"
                child = item["document"]
                child_link = dict(path=path, document_id=item["id"], source=child["source"])
                linked_sources.append(child_link)
                pending.append((child, path, child_link))
            value["assembly"]["documents"] = {"$tuple": []}
        if link is not None:
            component_evidence = reader_evidence(value, limit=1_000_000)
            link["counts"] = component_evidence["counts"]
            link["unresolved"] = component_evidence["unresolved"]
    evidence = reader_evidence(document, limit=1_000_000)
    evidence["mesh_arrays"] = mesh_arrays
    evidence["mesh_accounting"] = "whole_array_digests_only"
    evidence["linked_sources"] = linked_sources
    evidence["linked_document_accounting"] = "whole_document_digests_and_unresolved"
    evidence["counts_scope"] = "root_without_linked_documents"
    evidence["assembly_counts"] = {key: len(document["assembly"][key]["$tuple"])
                                   for key in ("definitions", "instances", "documents", "mates", "mate_groups", "mate_entities")}
    evidence["assembly_counts"]["documents"] = sum(
        link["path"].count("/assembly/documents/") == 1 for link in linked_sources
    )
    return evidence


def write_asset(asset, content, identity, directory, read):
    identity = {**identity, "source": asset}
    fingerprint = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    archive, encoded = read(content, asset["path"])
    receipt = {
        **identity, "fingerprint": fingerprint,
        "neutral_sha256": hashlib.sha256(encoded).hexdigest(),
        "serialization": "CadDocument JSON", "validation": "model_and_reconstruction_passed",
        "streams": sorted(archive.streams), **native_evidence(encoded, asset["format"] == "sldasm"),
    }
    receipt_bytes = (json.dumps(receipt, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    receipt_limit = 192 if asset["format"] == "sldasm" else 32
    if len(receipt_bytes) > receipt_limit * 1024 * 1024:
        raise ValueError(f"evidence receipt exceeds {receipt_limit} MiB")
    write_private(directory / "document.json", encoded)
    write_private(directory / "receipt.json", receipt_bytes)
    return {
        "fingerprint": fingerprint, "neutral_sha256": receipt["neutral_sha256"],
        "counts": receipt["counts"],
    }, len(encoded) + len(receipt_bytes)


def decode(root, manifest_path, asset_path, configuration, output):
    return decode_assets(root, manifest_path, [asset_path], configuration, output, batch=False)


def decode_assets(root, manifest_path, asset_paths, configuration, output, *, batch=True, session=None):
    if output.exists() or output.is_symlink():
        raise ValueError("output already exists; select an unused directory")
    if not 1 <= len(asset_paths) <= 1000 or len(set(asset_paths)) != len(asset_paths):
        raise ValueError("select 1–1000 distinct assets")
    manifest, manifest_bytes = load_manifest(manifest_path)
    revision = manifest["source_revision"]
    entries = read_tree(root, revision)
    assets = [pinned_asset(manifest, entries, path) for path in asset_paths]
    source_files, tool_files, sdk_revision = reader_state(root) if session is None else session.check()
    source_digest = hashlib.sha256(json.dumps(source_files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    options = {"configuration": configuration, "strict": True, "include_brep": True, "include_tessellation": True}
    identity = {
        "corpus_revision": revision, "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "sdk_revision": sdk_revision,
        "sdk_sources_sha256": source_digest, "tool_sources": tool_files,
        "python": sys.version, "options": options, "receipt_version": 1,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".reader-", dir=output.parent))
    try:
        results = []
        written = 0
        read = None if session is None else partial(session.read, configuration=configuration)
        with open_blob_batch(root) as process:
            for asset in assets:
                content = read_pinned_blob(process, asset)
                if read is None:
                    read = prepare_reader(root, configuration)
                directory = staging
                if batch:
                    directory = staging / hashlib.sha256(asset["path"].encode("utf-8")).hexdigest()
                    directory.mkdir(mode=0o700)
                if asset["format"] == "sldasm":
                    with tempfile.TemporaryDirectory(dir=staging) as temp:
                        siblings, sources = assembly_sources(manifest, entries, process, asset, Path(temp).resolve())
                        proof = dict(identity, assembly_sources=sources, component_resolution="pinned_components")
                        result, size = write_asset(asset, content, proof, directory, partial(read, siblings=siblings))
                else:
                    result, size = write_asset(asset, content, identity, directory, read)
                del content
                written += size
                if written > 4 * 1024 * 1024 * 1024:
                    raise ValueError("run output exceeds 4 GiB; select fewer assets")
                if batch:
                    result = {**result, "path": asset["path"], "directory": directory.name}
                results.append(result)
        if session is not None:
            session.check()
        elif (source_files, tool_files, sdk_revision) != reader_state(root):
            raise ValueError("SDK source changed during decoding; retry against a stable checkout")
        if batch:
            summary = {
                **identity, "assets": results, "counts": {"assets": len(results)},
                "semantic_qualification": "unverified", "portable_complete": False,
                "native_acceptance": "not_established",
            }
            write_private(staging / "summary.json", (json.dumps(summary, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))
            if output.exists() or output.is_symlink():
                raise ValueError("output already exists; select an unused directory")
            os.rename(staging, output)
            return {"output": str(output), "assets": results, "counts": summary["counts"], "portable_complete": False}
        output.mkdir(mode=0o700)
        try:
            for name in ("document.json", "receipt.json"):
                os.replace(staging / name, output / name)
        except BaseException:
            shutil.rmtree(output)
            raise
        return {"output": str(output), **results[0], "portable_complete": False}
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def main():
    parser = argparse.ArgumentParser(description="Decode pinned SOLIDWORKS parts and assemblies into research neutral JSON and explicit evidence")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--manifest", type=Path, default=Path(__file__).with_name("Corpus.json"))
    parser.add_argument("--asset", action="append")
    parser.add_argument("--batch", action="store_true", help="decode every supplied asset in order into a batch directory")
    parser.add_argument("--configuration")
    parser.add_argument("--native-verify", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--session", action="store_true", help="decode multiple offline requests over stdin JSON lines")
    parser.add_argument("--inference-root", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.session and (not args.asset or args.output is None):
        parser.error("--asset and --output are required outside session mode")
    try:
        root = args.root.resolve()
        if root != Path(__file__).resolve().parents[2]:
            raise ValueError("root must be this reader's SDK checkout")
        if args.configuration is not None and not 1 <= len(args.configuration) <= 256:
            raise ValueError("configuration must contain 1–256 characters")
        if args.inference_root is not None and not args.session:
            raise ValueError("an owned inference root requires session mode")
        if args.session:
            if args.asset or args.output is not None or args.batch or args.native_verify:
                raise ValueError("--session is offline and takes assets, batching and output only in its requests")
            from SolidworksReadSession import run_session

            return run_session(
                root, args.manifest, args.configuration,
                partial(reader_state, root, resident=True, inference=args.inference_root is not None), load_reader, decode_assets,
                inference_root=args.inference_root,
            )
        if args.batch:
            result = decode_assets(root, args.manifest, args.asset, args.configuration, args.output)
        else:
            result = decode(root, args.manifest, args.asset[-1], args.configuration, args.output)
        if args.native_verify:
            from NativeAcceptance.ReaderBatch import VerifyReader

            directories = [args.output / entry["directory"] for entry in result["assets"]] if args.batch else None
            verification = VerifyReader(args.root.resolve(), "solidworks", args.output, directories=directories)
            result["native_verification"] = {key: verification[key] for key in ("status", "action") if key in verification}
        print(json.dumps(result, sort_keys=True))
        if args.native_verify and verification["status"] != "passed":
            return 4 if verification["status"] == "api_unavailable" else 5
        return 0
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError) as error:
        print(json.dumps({"error": str(error)[:2048], "portable_complete": False}, sort_keys=True), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
