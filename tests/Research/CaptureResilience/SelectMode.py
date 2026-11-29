# independent failure sequences must exercise recovery without growing the owned process fixture
def SelectMode(ModeName: str, Attempt: int) -> str | None:
    if ModeName in ("runner-rpc", "shutdown-rpc", "shutdown-always-rpc"):
        if Attempt == 1:
            return None if ModeName == "runner-rpc" else "shutdown"
        if Attempt == 2 or ModeName == "shutdown-always-rpc":
            return "rpc"
        return "ok"
    if ModeName == "always-rpc":
        return "rpc"
    return "ok" if Attempt > 1 else ModeName
