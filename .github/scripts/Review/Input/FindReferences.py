import subprocess as ProcessTools


# source references must be read from immutable git objects without executing proposed code
def FindReferences(Names: list[str], Revision: str) -> list[str]:
    SearchArgs = ["git", "grep", "--fixed-strings", "--files-with-matches"]
    for SearchName in Names:
        SearchArgs.extend(["-e", SearchName])
    Search = ProcessTools.run(
        [*SearchArgs, Revision, "--", "*.py", "*.ts", "*.tsx", "*.js", "*.cjs"],
        capture_output=True,
        check=False,
        timeout=10,
    )
    if Search.returncode not in (0, 1) or len(Search.stdout) > 64000:
        return []
    return [
        MatchLine.partition(":")[2]
        for MatchLine in Search.stdout.decode("utf-8").splitlines()
    ]
