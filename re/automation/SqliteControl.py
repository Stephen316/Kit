import json
import sqlite3
import sys
import time


# lock waits must finish before the adapter loses its controller process
LOCK_WAIT_SECONDS = 90


# retained error identity distinguishes contention from storage and schema failures
def error_detail(error):
    return {
        "type": type(error).__name__,
        "message": str(error)[:2048],
        "sqlite_errorcode": getattr(error, "sqlite_errorcode", None),
        "sqlite_errorname": getattr(error, "sqlite_errorname", None),
    }


# only transaction boundaries may repeat without replaying filesystem publication or accounting
def control(db, statement, deadline):
    if statement not in {"PRAGMA user_version", "PRAGMA journal_mode=DELETE", "BEGIN IMMEDIATE", "COMMIT"}:
        raise ValueError("unsupported retryable controller statement")
    started = time.monotonic()
    retries = 0
    while True:
        try:
            return db.execute(statement)
        except sqlite3.OperationalError as error:
            code = getattr(error, "sqlite_errorcode", None)
            if code is None or code & 255 != sqlite3.SQLITE_BUSY:
                raise
            if statement == "COMMIT" and not db.in_transaction:
                raise
            remaining = deadline - time.monotonic()
            if retries == 0 or remaining <= 0:
                sys.stderr.write(json.dumps({
                    "event": "controller_sqlite_busy", "statement": statement,
                    "retries": retries, "wait_seconds": time.monotonic() - started,
                    "exhausted": remaining <= 0, **error_detail(error),
                }, ensure_ascii=True) + "\n")
                sys.stderr.flush()
            if remaining <= 0:
                raise
            retries += 1
            time.sleep(min(remaining, 0.05 + min(retries, 10) * 0.025))
