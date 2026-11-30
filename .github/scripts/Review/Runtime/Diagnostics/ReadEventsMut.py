from typing import BinaryIO

from Runtime.Diagnostics.KeepUsageMut import KeepUsageMut

from Runtime.Diagnostics.CountEventMut import CountEventMut
from Runtime.Diagnostics.KeepSessionMut import KeepSessionMut


# event payloads may contain credentials so only fixed counters may survive the process boundary
def ReadEventsMut(
    Stream: BinaryIO,
    Counts: dict[str, int],
    Sessions: BinaryIO,
    Usage: BinaryIO | None = None,
) -> None:
    Pending = b""
    IsDiscarding = False
    while Chunk := Stream.read(65536):
        for Index, Piece in enumerate(Chunk.split(b"\n")):
            if Index:
                if not IsDiscarding:
                    CountEventMut(Pending, Counts)
                    KeepSessionMut(Pending, Sessions)
                    if Usage is not None:
                        KeepUsageMut(Pending, Usage)
                Pending = b""
                IsDiscarding = False
            if len(Pending) + len(Piece) > 1048576:
                Pending = b""
                IsDiscarding = True
                Counts["oversized_lines"] += 1
                KeepSessionMut(b"invalid", Sessions)
            elif not IsDiscarding:
                Pending += Piece
    if Pending and not IsDiscarding:
        Counts["truncated_lines"] += 1
        KeepSessionMut(b"invalid", Sessions)
