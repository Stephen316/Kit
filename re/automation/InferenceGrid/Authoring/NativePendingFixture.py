import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from InferenceGrid.Authoring.NativePending import HasNativeWork


def probe(directory):
    for _ in sys.stdin:
        try:
            result = {"pending": HasNativeWork(directory)}
        except (sqlite3.Error, ValueError) as error:
            result = {"error": type(error).__name__, "code": getattr(error, "sqlite_errorcode", None)}
        print(json.dumps(result), flush=True)


def check(directory):
    directory.mkdir()
    database = directory / "ledger.sqlite3"
    with closing(sqlite3.connect(database, isolation_level=None)) as state:
        state.executescript("""
            PRAGMA user_version=4;
            CREATE TABLE jobs(id TEXT PRIMARY KEY, state TEXT);
            CREATE TABLE resources(name TEXT PRIMARY KEY, available INTEGER);
            CREATE TABLE job_resources(job_id TEXT, resource TEXT);
            INSERT INTO jobs VALUES ('native', 'completed');
            INSERT INTO resources VALUES ('oracle', 1);
            INSERT INTO job_resources VALUES ('native', 'oracle');
        """)
        command = [sys.executable, "-B", __file__, "probe", str(directory)]
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as child:
            def request():
                child.stdin.write("poll\n")
                child.stdin.flush()
                return json.loads(child.stdout.readline())

            try:
                before = database.read_bytes()
                assert request() == {"pending": False}
                state.execute("BEGIN EXCLUSIVE")
                assert request() == {"pending": True}
                assert request() == {"pending": True}
                state.execute("ROLLBACK")
                assert request() == {"pending": False}
                assert database.read_bytes() == before
                state.execute("UPDATE jobs SET state='waiting_application'")
                assert request() == {"pending": True}
                state.execute("UPDATE resources SET available=0")
                assert request() == {"pending": False}
                state.executescript("""
                    CREATE TABLE fusion_restart_pairs(phase_b TEXT, a_receipt TEXT, final_evidence TEXT);
                    INSERT INTO fusion_restart_pairs VALUES ('native','accepted',NULL);
                """)
                assert request() == {"pending": True}
                state.execute("UPDATE fusion_restart_pairs SET final_evidence='accepted'")
                assert request() == {"pending": False}
                state.execute("PRAGMA user_version=99")
                assert request()["error"] == "ValueError"
                state.execute("PRAGMA user_version=4")
                state.execute("DROP TABLE jobs")
                assert request() == {"error": "OperationalError", "code": sqlite3.SQLITE_ERROR}
            finally:
                child.stdin.close()
                child.wait(timeout=10)
                if child.returncode:
                    raise RuntimeError(child.stderr.read())
    database.unlink()
    missing = subprocess.run(command, input="poll\n", capture_output=True, text=True,
                             check=True, timeout=10)
    assert json.loads(missing.stdout) == {"error": "OperationalError", "code": sqlite3.SQLITE_CANTOPEN}
    database.write_bytes(b"not a sqlite database")
    corrupt = subprocess.run(command, input="poll\n", capture_output=True, text=True,
                             check=True, timeout=10)
    assert json.loads(corrupt.stdout) == {"error": "DatabaseError", "code": sqlite3.SQLITE_NOTADB}
    print(json.dumps({"status": "passed", "exclusive_lock_polls": 2,
                      "release_resumed": True, "read_only_bytes_unchanged": True,
                      "non_contention_errors_preserved": 4}))


if __name__ == "__main__":
    if sys.argv[1] == "probe":
        probe(Path(sys.argv[2]))
    else:
        check(Path(sys.argv[2]))
