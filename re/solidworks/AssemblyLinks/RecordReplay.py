import argparse
import hashlib
import json
from pathlib import Path


def collect(roots):
    result = {}
    for root in roots:
        for path in sorted(root.rglob("receipt.json")):
            receipt_bytes = path.read_bytes()
            receipt = json.loads(receipt_bytes)
            source = receipt["source"]["path"]
            if source in result:
                raise ValueError("duplicate source in replay collection")
            document_bytes = path.with_name("document.json").read_bytes()
            document_hash = hashlib.sha256(document_bytes).hexdigest()
            if document_hash != receipt["neutral_sha256"]:
                raise ValueError("document differs from receipt")
            result[source] = dict(
                source=receipt["source"],
                corpus_revision=receipt["corpus_revision"],
                sdk_revision=receipt["sdk_revision"],
                sdk_sources_sha256=receipt["sdk_sources_sha256"],
                tool_sources=receipt["tool_sources"],
                python=receipt["python"],
                document_sha256=document_hash,
                receipt_sha256=hashlib.sha256(receipt_bytes).hexdigest(),
                document_bytes=len(document_bytes),
                receipt_bytes=len(receipt_bytes),
                assembly_counts=receipt["assembly_counts"],
                root_counts=receipt["counts"],
                linked_documents=[dict(
                    source=item["source"]["path"], sha256=item["source"]["sha256"],
                    format=item["source"]["format_id"], counts=item["counts"],
                ) for item in receipt["linked_sources"]],
            )
    return result


def main():
    parser = argparse.ArgumentParser(description="Record independent pinned assembly replay equality")
    parser.add_argument("--first", type=Path, action="append", required=True)
    parser.add_argument("--second", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    first, second = collect(args.first), collect(args.second)
    if not first or first != second:
        raise ValueError("independent process artifacts differ")
    report = dict(
        scope="offline pinned assembly component links only",
        replay="documents and receipts byte identical across independent CLI processes",
        portable_complete=False, native_acceptance="not_established",
        sources=[first[key] for key in sorted(first)],
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as target:
        json.dump(report, target, indent=2, sort_keys=True, ensure_ascii=False)
        target.write("\n")
    print(json.dumps({"sources": len(first), "replay": report["replay"]}))


if __name__ == "__main__":
    main()
