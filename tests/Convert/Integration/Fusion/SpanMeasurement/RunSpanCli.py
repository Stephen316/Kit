from pathlib import Path as FilePath
from subprocess import CompletedProcess

from tests.Convert.Integration.Fusion.RunFusionCli import RunFusionCli


# publication and conversion must cross the actual public command line boundary
def RunSpanCli(
    Directory: FilePath, ModuleName: str, *Arguments: str
) -> CompletedProcess[str]:
    return RunFusionCli(Directory, ModuleName, *Arguments)
