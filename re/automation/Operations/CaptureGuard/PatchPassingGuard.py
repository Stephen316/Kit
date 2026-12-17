import hashlib


def PatchPassingGuard(raw, expected_sha256):
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("guard source differs from the reviewed patch input")
    source = raw.decode("utf-8").replace("\r\n", "\n")
    patches = [
        (
            "from ParallelHost import ParallelHost\n",
            "from ParallelHost import ParallelHost\nfrom PassingSuccessor import SelectBases\n",
        ),
        (
            "    default=BuildAuthorPlan({'solidworks':catalogue},pin,ModeValue=mode)\n    bases=[sample for sample in default['samples'].values() if sample['case']['recipe'] not in ('P05','revolve-cut')]\n",
            "    bases=[]\n    for selection_mode in ('qualification','holdout','discovery'):\n        default=BuildAuthorPlan({'solidworks':catalogue},pin,ModeValue=selection_mode)\n        bases.extend(dict(sample,successor_mode=selection_mode) for sample in default['samples'].values())\n    bases,selection_receipt=SelectBases(bases,entries,pin)\n    mode=next((candidate for candidate in (mode,'qualification','holdout','discovery') if any(sample['successor_mode']==candidate for sample in bases)))\n    bases=[sample for sample in bases if sample['successor_mode']==mode]\n    selection_receipt['mode']=mode\n",
        ),
        (
            "    entry.update(sealed=True,memory_admission=host_policy.last_admission)\n",
            "    entry.update(sealed=True,memory_admission=host_policy.last_admission,passing_selection=selection_receipt)\n",
        ),
    ]
    for before, after in patches:
        if source.count(before) != 1:
            raise ValueError(
                "guard patch anchor absent or ambiguous: " + before.splitlines()[0]
            )
        source = source.replace(before, after)
    compile(source, "GuardCombined.py", "exec")
    return source.encode()


if __name__ == "__main__":
    import argparse
    import pathlib

    parser = argparse.ArgumentParser()
    parser.add_argument("--guard", type=pathlib.Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    candidate = PatchPassingGuard(args.guard.read_bytes(), args.sha256)
    with args.output.open("xb") as output:
        output.write(candidate)
