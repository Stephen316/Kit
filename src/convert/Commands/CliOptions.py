from argparse import Namespace
from pathlib import Path as FilePath

from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanFinishMode import (
    KSpanFinishMode,
)


# all command branches need one parsed options shape with predictable defaults
class CliOptions(Namespace):

    # unused command options need safe defaults before argument parsing selects a branch
    def __init__(self) -> None:
        super().__init__()
        self.Command = ""
        self.Source = FilePath()
        self.Destination: FilePath | None = None
        self.SourceFormat: str | None = None
        self.DestFormat: str | None = None
        self.Configuration: str | None = None
        self.FormatName: str | None = None
        self.JsonOutput = False
        self.Overwrite = False
        self.NativeMeasurePath: FilePath | None = None
        self.CandidatePath: FilePath | None = None
        self.FinishMode: KSpanFinishMode = "shared"
        self.ReceiptPath: FilePath | None = None
        self.EvidencePath: FilePath | None = None
        self.Partial = False
        self.Offline = False
        self.Layer = "neutral"
        self.StreamName: str | None = None
        self.ResearchRoot: FilePath | None = None
        self.ResearchTool = ""
        self.ToolArgs: list[str] = []
