from pathlib import Path as FilePath
from subprocess import CompletedProcess

from tests.Convert.Integration.Fusion.RunFusionCli import RunFusionCli


# both preparation entry points must cross the actual interpreter process boundary
def RunPrepCli(
    Directory: FilePath, ModuleName: str, *Arguments: str
) -> CompletedProcess[str]:
    return RunFusionCli(Directory, ModuleName, "prepare-fusion", *Arguments)
