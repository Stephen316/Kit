from pathlib import Path as FilePath


# byte snapshots cover the destination inputs custody and any unexpected staging files
def ReadTreeBytes(Directory: FilePath) -> dict[str, bytes]:
    return {
        ItemPath.relative_to(Directory).as_posix(): ItemPath.read_bytes()
        for ItemPath in Directory.rglob("*")
        if ItemPath.is_file()
    }


# the same assertion applies to both an absent destination and existing caller bytes
def CheckUntouched(Directory: FilePath, Expected: dict[str, bytes]) -> None:
    assert ReadTreeBytes(Directory) == Expected
