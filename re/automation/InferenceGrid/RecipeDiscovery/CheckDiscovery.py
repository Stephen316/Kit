# SPDX-License-Identifier: MIT
from argparse import ArgumentParser
from hashlib import sha256
from json import dumps, loads
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[4] / "src")]

from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
from InferenceGrid.Authoring.ReadCases import ReadOverrides
from InferenceGrid.FeatureCatalogue import ReadCatalogue


# real command and planner boundaries prove generated overrides survive the existing execution admission contract
def CheckDiscovery():
    Parser = ArgumentParser(allow_abbrev=False)
    Parser.add_argument("--catalogue", type=Path, required=True)
    Parser.add_argument("--revision", required=True)
    Parser.add_argument("--output", type=Path, required=True)
    Args = Parser.parse_args()
    Root = Path(__file__).resolve().parents[4]
    Script = Path(__file__).with_name("RunDiscovery.py")
    Catalogue = ReadCatalogue(Args.catalogue, None)
    Counts, Pins = {}, {}
    with TemporaryDirectory() as Workspace:
        Work = Path(Workspace)
        for Mode in ("discovery", "qualification", "holdout"):
            Seen = set()
            Expected = BuildAuthorPlan({"solidworks": Catalogue}, Args.revision,
                                      ModeValue=Mode, GridValue="three-values")
            for Index in range(1, 200):
                Destination = Work / f"{Mode}{Index}.json"
                Command = [sys.executable, "-B", str(Script), "--catalogue", str(Args.catalogue.resolve()),
                           "--mode", Mode, "--revision", Args.revision,
                           "--output", str(Destination), "--limit", "7"]
                for Identity in sorted(Seen):
                    Command.extend(["--seen", Identity])
                Result = run(Command, cwd=Root, capture_output=True, text=True, timeout=120, check=False)
                if Result.returncode:
                    raise ValueError(Result.stdout + Result.stderr)
                Report = loads(Destination.read_bytes())
                if Report["generation_errors"] or Report["native_acceptance"] != "not_established":
                    raise ValueError("unexpected generation failure or acceptance claim")
                if Seen.intersection(Report["samples"]):
                    raise ValueError("generation repeated an already scheduled sample")
                if len(Report["samples"]) > 7:
                    raise ValueError("batch limit was not enforced")
                if not Report["samples"]:
                    if Report["status"] != "supported_builders_exhausted" or Report["remaining"]:
                        raise ValueError("exhaustion did not retain an explicit bounded status")
                    break
                CasePath = Work / "Cases.json"
                CasePath.write_text(dumps(Report["authoring_cases"]), encoding="utf-8")
                Selections = ReadOverrides(CasePath, {"solidworks": Catalogue}, Mode)
                Replayed = {"solidworks:" + Selection["case"]["id"]: Selection for Selection in Selections}
                if Replayed != {Identity: Sample["selection"] for Identity, Sample in Report["samples"].items()}:
                    raise ValueError("generated overrides did not recompile identically")
                Prepared = BuildAuthorPlan({"solidworks": Catalogue}, Args.revision, CasePath, Mode)
                if Prepared["samples"] != Replayed:
                    raise ValueError("existing planner did not preserve generated cases")
                Seen.update(Replayed)
                Counts[Mode] = {"samples": len(Seen), "inventory": Report["inventory"]["counts"]}
                Pins[Mode] = Report["inventory"]["source_tree_sha256"]
            else:
                raise ValueError("bounded pagination did not exhaust")
            if Seen != set(Expected["samples"]):
                raise ValueError("pagination dropped or invented existing executable cases")
        Destination = Work / "Refusal.json"
        Base = [sys.executable, "-B", str(Script), "--catalogue", str(Args.catalogue.resolve()),
                "--revision", Args.revision, "--output", str(Destination)]
        Refusals = 0
        for Extra in (["--mode", "unknown"], ["--limit", "0"], ["--seen", "bad"],
                      ["--revision", "main"], ["--catalogue-sha256", "0" * 64]):
            Result = run([*Base, *Extra], cwd=Root, capture_output=True, text=True, timeout=120, check=False)
            if Result.returncode == 0 or Destination.exists():
                raise ValueError("invalid command published a recipe report")
            Refusals += 1
        Result = run(Base, cwd=Root, capture_output=True, text=True, timeout=120, check=False)
        if Result.returncode:
            raise ValueError(Result.stdout + Result.stderr)
        Before = sha256(Destination.read_bytes()).hexdigest()
        Result = run(Base, cwd=Root, capture_output=True, text=True, timeout=120, check=False)
        if Result.returncode == 0 or sha256(Destination.read_bytes()).hexdigest() != Before:
            raise ValueError("existing output was overwritten")
        Evidence = {"schema_version": 1, "catalogue_sha256": Catalogue["catalogue_sha256"],
                    "scheduling_revision": Args.revision, "modes": Counts, "source_trees": Pins,
                    "refusals": Refusals + 1, "native_acceptance": "not_established"}
    Args.output.parent.mkdir(parents=True, exist_ok=True)
    with Args.output.open("x", encoding="utf-8", newline="\n") as Stream:
        Stream.write(dumps(Evidence, sort_keys=True, indent=2) + "\n")
    print(dumps(Evidence, sort_keys=True))


if __name__ == "__main__":
    CheckDiscovery()
