import re as RegexTools


# authenticated api requests must remain github routes without options or alternate hosts
def CheckRoute(RouteName: str) -> str:
    if len(RouteName) > 2048 or not RegexTools.fullmatch(
        r"(?:repos|orgs|apps|users)/[A-Za-z0-9_./?&=:%+~\[\]-]+", RouteName
    ):
        raise ValueError("Unexpected API route")
    CheckedRoute = RegexTools.sub(
        r"/compare/[0-9a-f]{40}\.\.\.[0-9a-f]{40}(?=\?|$)",
        "/compare/revisions",
        RouteName,
    )
    if (
        ".." in CheckedRoute
        or "%2e" in CheckedRoute.lower()
        or "%2f" in CheckedRoute.lower()
    ):
        raise ValueError("Unexpected API traversal")
    return RouteName
