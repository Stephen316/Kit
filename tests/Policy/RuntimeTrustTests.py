from pathlib import Path
from ssl import create_default_context
from subprocess import run
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest as Pytest


# exported public authorities must establish verified tls before the account runtime can contact its service
@Pytest.mark.parametrize("CaseName", ("valid", "argument"))
def CheckRuntimeTls(CaseName: str) -> None:
    with TemporaryDirectory() as TempName:
        TrustPath = Path(TempName) / "ca-certificates.crt"
        Result = run(
            [
                "node",
                str(
                    Path(__file__).resolve().parents[2]
                    / ".github/scripts/Review/Runtime/WriteTrust.cjs"
                ),
            ]
            + (["Outside.pem"] if CaseName == "argument" else []),
            cwd=TempName,
            check=False,
            capture_output=True,
            timeout=20,
        )
        if CaseName == "argument":
            assert Result.returncode != 0
            assert not TrustPath.exists()
            assert not (Path(TempName) / "Outside.pem").exists()
            return
        assert Result.returncode == 0, Result.stderr
        TrustData = create_default_context(cafile=str(TrustPath))
        assert TrustData.cert_store_stats()["x509_ca"] > 0
        try:
            with urlopen(
                "https://chatgpt.com/", context=TrustData, timeout=30
            ) as Response:
                StatusCode = Response.status
        except HTTPError as ErrorInfo:
            StatusCode = ErrorInfo.code
            ErrorInfo.close()
        assert 100 <= StatusCode < 600
