from pathlib import Path as FilePath
from shutil import copyfile as CopyFile
from subprocess import run as RunProcess


# a disposable checkout provides a real revision pin while the child reports unresolved terminal work
def PrepareFixture(TmpPath: FilePath) -> FilePath:
    Checkout = TmpPath / "Checkout"
    ChildPath = Checkout / "re/automation/InferenceGrid/RunFeatureCatalogue.py"
    ChildPath.parent.mkdir(parents=True)
    _ = (Checkout / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    _ = (Checkout / "uv.lock").write_text("version = 1\n", encoding="utf-8")
    _ = CopyFile(FilePath(__file__).with_name("CatalogueSettledChild.py"), ChildPath)
    _ = RunProcess(
        ["git", "init", "-q", "--initial-branch=fix/catalogue-fixture", str(Checkout)],
        check=True,
        timeout=30,
    )
    Command = [
        "git",
        "-C",
        str(Checkout),
        "-c",
        "user.name=Catalogue process fixture",
        "-c",
        "user.email=catalogue@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "--allow-empty",
        "-qm",
        "Pin catalogue fixture",
    ]
    _ = RunProcess(Command, check=True, timeout=30)
    return Checkout
