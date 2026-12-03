import os
from pathlib import Path
import runpy
import sys


script, request, destination = map(Path, sys.argv[1:])
assert set(Path.cwd().iterdir()) == {request}
assert destination not in set(Path.cwd().iterdir())


def audit(event, args):
    if event in ("subprocess.Popen", "socket.connect", "os.exec", "os.system", "os.posix_spawn"):
        raise RuntimeError(f"source-free generator attempted native dispatch: {event}")
    if event == "import" and str(args[0]).partition(".")[0] in ("adsk", "win32com", "comtypes"):
        raise RuntimeError(f"source-free generator imported CAD automation: {args[0]}")
    if event != "open" or not isinstance(args[0], (str, bytes)):
        return
    path = Path(os.fsdecode(args[0]))
    if path.suffix.casefold() in (".f3d", ".f3z"):
        if path.resolve() != destination or args[2] & (os.O_WRONLY | os.O_RDWR) != os.O_WRONLY:
            raise RuntimeError(f"source-free generator attempted native archive input: {path.name}")


sys.addaudithook(audit)
sys.path.insert(0, str(script.parent))
sys.argv = [str(script), str(request), str(destination)]
runpy.run_path(str(script), run_name="__main__")
