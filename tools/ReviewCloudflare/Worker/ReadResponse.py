from json import dumps

from workers import Response


# every public response needs consistent browser security and secret exclusion
def ReadResponse(Status: int, Message: str) -> Response:
    return Response(
        dumps({"status": Message}),
        status=Status,
        headers={
            "content-type": "application/json",
            "content-security-policy": "default-src 'none'; frame-ancestors 'none'",
            "strict-transport-security": "max-age=31536000; includeSubDomains",
            "x-content-type-options": "nosniff",
            "cache-control": "no-store",
        },
    )
