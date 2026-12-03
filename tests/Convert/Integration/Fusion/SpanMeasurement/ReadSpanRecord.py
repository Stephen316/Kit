from pathlib import Path as FilePath


# existing research records demonstrate refusal of real prequalification artifacts
def ReadSpanRecord(Filename: str) -> bytes:
    Scope = FilePath(__file__).resolve().parents[5] / "re" / "Fusion"
    return (
        Scope / "SwarmSpanNativeAudit" / "SpanPreparation" / "EndpointColor" / Filename
    ).read_bytes()
