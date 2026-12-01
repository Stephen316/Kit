from hashlib import sha256 as HashBytes
from pathlib import Path as FilePath

# the regression binds a tracked ordinary front plane sketch archive to exact bytes
KSource = (
    FilePath(__file__).resolve().parents[4]
    / "re/automation/PairedCaptures/P03"
    / "solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT"
)

# an unexpected fixture substitution would invalidate the archive reference control
KSourceSha = "db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357"

# a previously published output must survive every refusal
KPreviousOutput = b"occupied Fusion output"

# a companion must survive before the writer can stage an unsupported document
KPreviousCompanion = b"occupied companion"


# each public process uses the same inputs and checks the same publication boundary
def PrepareTarget(Directory: FilePath) -> tuple[FilePath, FilePath]:
    assert HashBytes(KSource.read_bytes()).hexdigest() == KSourceSha
    Target = Directory / "occupied.f3d"
    Companion = Directory / "occupied.resources"
    _ = Target.write_bytes(KPreviousOutput)
    _ = Companion.write_bytes(KPreviousCompanion)
    return Target, Companion


# refusing conversion preserves the existing publication and does not leave staging artifacts
def CheckTarget(Target: FilePath, Companion: FilePath) -> None:
    assert Target.read_bytes() == KPreviousOutput
    assert Companion.read_bytes() == KPreviousCompanion
    assert set(Target.parent.iterdir()) == {Target, Companion}
