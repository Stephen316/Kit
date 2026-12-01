from os import link as LinkFile
from pathlib import Path as FilePath


# linked and lexical paths need real filesystem identities rather than string equality
def AliasTargets(Source: FilePath) -> tuple[FilePath, ...]:
    Nested = Source.parent / "nested"
    Hardlink = Source.with_name("hardlink.f3d")
    Symlink = Source.with_name("symlink.f3d")
    Nested.mkdir()
    LinkFile(Source, Hardlink)
    Symlink.symlink_to(Source)
    return Source, Nested / ".." / Source.name, Hardlink, Symlink
