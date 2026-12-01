import json as JsonCodec
import os as OsModule
import tempfile as TempFiles
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path as FilePath

from tests.Research.FusionChecks import ReportCensus, VerifyChunk
from tests.Research.FusionClient import FusionAssets, KControlAsset, ReadChunk
from tests.Research.Census.CollectFusion import CollectFusion
from tests.Research.FusionOutcomes import CheckOutcomes


# a single valid part cannot establish coverage of the pinned fusion source inventory
def CheckFusionSet() -> None:
    AssetMap = {str(Asset["path"]): Asset for Asset in FusionAssets()}
    assert len(AssetMap) == 714
    PathList = sorted(AssetMap)
    ChunkCount = max(1, min(8, OsModule.cpu_count() or 1))
    ChunkList = [PathList[Index::ChunkCount] for Index in range(ChunkCount)]
    with TempFiles.TemporaryDirectory() as TempPath:
        TargetList = [FilePath(TempPath) / str(Index) for Index in range(ChunkCount)]
        with ThreadPoolExecutor(max_workers=ChunkCount) as WorkerPool:
            Results = list(WorkerPool.map(ReadChunk, TargetList, ChunkList))
        Entries: list[dict[str, str]] = []
        for TargetPath, ResultInfo in Results:
            assert ResultInfo.returncode in (0, 3), ResultInfo.stderr
            Entries += VerifyChunk(TargetPath, AssetMap)
        CensusPath = CollectFusion(TargetList, FilePath(TempPath))
        CheckOutcomes(CensusPath, FilePath(TempPath))
    assert sorted(Entry["path"] for Entry in Entries) == PathList
    Control = next(Entry for Entry in Entries if Entry["path"] == KControlAsset)
    assert Control["outcome"] == "decoded"
    assert Control["reader_mode"] == "strict"
    ReportCensus(Entries)


# unsupported legacy offsets must retain their pinned diagnostic through the real reader process
def CheckOffsetCase(TmpPath: FilePath) -> None:
    AssetPath = "re/Fusion/Study/extents-f0f33a9a605f/offset_negative.f3d"
    AssetMap = {str(Asset["path"]): Asset for Asset in FusionAssets()}
    TargetPath, Outcome = ReadChunk(TmpPath / "Reader", [AssetPath])
    assert Outcome.returncode in (0, 3), Outcome.stderr
    (Entry,) = VerifyChunk(TargetPath, AssetMap)
    assert Entry["path"] == AssetPath
    assert Entry["outcome"] == "decoded" and Entry["reader_mode"] == "partial"
    Receipt = JsonCodec.loads(
        (TargetPath / Entry["directory"] / "receipt.json").read_text()
    )
    assert Receipt["strict_rejection"] == (
        "Unsupported native Fusion DcExtrudeFeature.profileLocaltionType"
    )
    assert Receipt["semantic_qualification"] == "unverified"
    assert Receipt["native_acceptance"] == "not_established"
    assert Receipt["portable_complete"] is False
