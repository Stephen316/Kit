from typing import BinaryIO


# failures must expose actionable categories without exposing private model or authentication text
def CheckFailureMut(ErrorFile: BinaryIO, ReturnCode: int) -> None:
    ErrorFile.seek(max(0, ErrorFile.tell() - 65536))
    ErrorText = ErrorFile.read().decode(errors="replace").lower()
    for Marker, Category in (
        ("session budget", "review spending budget exhausted"),
        (
            "refresh_token_reused",
            "account refresh token was already rotated",
        ),
        ("refresh token", "account refresh failed"),
        ("401 unauthorized", "account authentication was rejected"),
        ("model_not_found", "requested model is unavailable"),
        ("not supported", "requested capability is unsupported"),
        ("unknown feature", "runtime feature configuration was rejected"),
        (
            "unexpected argument",
            "runtime command configuration was rejected",
        ),
        (
            "permission denied",
            "runtime filesystem or sandbox permission was denied",
        ),
        ("bwrap:", "linux sandbox initialization failed"),
        ("landlock", "linux sandbox initialization failed"),
        ("operation not permitted", "container operation was denied"),
        ("unknownissuer", "runtime certificate authority is unavailable"),
        (
            "certificate verify failed",
            "runtime certificate verification failed",
        ),
        (
            "invalid peer certificate",
            "runtime certificate verification failed",
        ),
        ("error sending request", "account service connection failed"),
        ("rate limit", "account service rate limit was reached"),
        ("quota", "account service quota was reached"),
    ):
        if Marker in ErrorText:
            raise RuntimeError(f"Review runtime failed: {Category}") from None
    raise RuntimeError(f"Review runtime exited with status {ReturnCode}")
