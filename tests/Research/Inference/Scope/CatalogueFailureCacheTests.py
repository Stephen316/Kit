# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from importlib import import_module as ImportModule
from json import dumps as EncodeJson, loads as DecodeJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import argv as Arguments, executable as PythonBinary, path as ModulePaths

# the process imports the actual checkout sdk rather than an installed reader
KRepoRoot = FilePath(__file__).resolve().parents[4]


# corrupted immutable cache objects must fail before any cached decode can be reused
def IsCacheBroken(StorePath: FilePath, Content: bytes, NameValue: str) -> bool:
    RecoveryType = ImportModule("FailureRecovery.Store").RecoveryStore
    CacheType = ImportModule("FailureRecovery.DecodeCache").DecodeCache
    with RecoveryType(StorePath) as Recovery:
        Cache = CacheType(KRepoRoot, Recovery)
        Saved = Recovery.db.execute(
            "SELECT artifact FROM failure_cache WHERE stage='public_decode_document'"
        ).fetchone()[0]
        _ = Recovery.objects.path(Saved).write_bytes(b"corrupt cached metadata")
        try:
            Cache.decode(Content, "solidworks", NameValue, None, {"probe": "corrupt"})
        except ValueError:
            return True
    return False


# a fresh process exercises the public reader and immutable artifact store with durable ledger
def RunCacheProbe(StorePath: FilePath) -> None:
    ModulePaths[:0] = [str(KRepoRoot / "re/automation"), str(KRepoRoot / "src")]
    LedgerType = ImportModule("Ledger").Ledger
    RecoveryType = ImportModule("FailureRecovery.Store").RecoveryStore
    CacheType = ImportModule("FailureRecovery.DecodeCache").DecodeCache
    Source = KRepoRoot / "re/solidworks/examples/.SLDPRT/example.SLDPRT"
    with LedgerType(StorePath, create=True):
        pass
    with RecoveryType(StorePath) as Recovery:
        ColdCache = CacheType(KRepoRoot, Recovery)
        First, Neutral = ColdCache.decode(
            Source.read_bytes(), "solidworks", Source.name, None, {"probe": "first"}
        )
        WarmCache = CacheType(KRepoRoot, Recovery)
        Second, Repeated = WarmCache.decode(
            Source.read_bytes(), "solidworks", Source.name, None, {"probe": "second"}
        )
        assert Neutral == Repeated and First["status"] == Second["status"]
        assert WarmCache.stats["public_decode_document"]["hits"] == 1
        assert WarmCache.stats["research_evidence"]["hits"] == 1
        Rejected = IsCacheBroken(StorePath, Source.read_bytes(), Source.name)
        assert Rejected
        print(
            EncodeJson(
                {
                    "cold": ColdCache.stats,
                    "warm": WarmCache.stats,
                    "status": Second["status"],
                    "corrupt_rejected": Rejected,
                }
            ),
            flush=True,
        )


# the integration runner keeps decoder execution behind a real python process boundary
def CheckCacheReuse(TmpPath: FilePath) -> None:
    Result = RunProcess(
        [PythonBinary, "-B", str(FilePath(__file__)), str(TmpPath / "Store")],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert Result.returncode == 0, Result.stderr
    Receipt = DecodeJson(Result.stdout)
    assert Receipt["cold"]["public_decode_document"]["misses"] == 1
    assert Receipt["warm"]["public_decode_document"]["hits"] == 1


# the ordinary controller entry point owns initialization and exposes the cluster queue
def CheckQueueView(TmpPath: FilePath) -> None:
    Command = [
        PythonBinary,
        "-B",
        str(KRepoRoot / "re/automation/Controller.py"),
        "--store",
        str(TmpPath / "Store"),
    ]
    Initialized = RunProcess(
        [*Command, "init"], capture_output=True, text=True, timeout=30, check=False
    )
    assert Initialized.returncode == 0, Initialized.stderr
    Status = RunProcess(
        [*Command, "failure-status"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert Status.returncode == 0, Status.stderr
    Receipt = DecodeJson(Status.stdout)
    assert Receipt["clusters"] == [] and Receipt["complete"] is False
    assert Receipt["repair_provider"] == "not_configured"


if __name__ == "__main__":
    RunCacheProbe(FilePath(Arguments[1]))
