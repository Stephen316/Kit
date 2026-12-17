import argparse
import sqlite3
import sys
from pathlib import Path

from BindingBatch import bind_batch
from EventHistory import event_window
from GroupClaims import claim_group, read_group, renew_group, write_group
from GroupFinish import finish_group
from Ledger import Ledger
from HeldCaptureFence import Install as InstallHeldCaptureFence
from FailureRecovery.Commands import AddCommands as AddFailureCommands, Dispatch as DispatchFailure
from OutputManifest import InvalidOutput
from PrioritySchedule import schedule
from Records import StaleLease, canonical, read_record
from RecoveryFence import StaleOwner, check_owner, owner_digest, rotate_owner
from SingleClaim import claim_to_file
from SqliteControl import error_detail
from SharedQueue.Commands import add_commands as add_shared_commands, dispatch as shared_dispatch


def main():
    sys.stderr.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(description="Local deterministic research job and evidence controller")
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--owner")
    commands = parser.add_subparsers(dest="command", required=True)
    add_shared_commands(commands)
    AddFailureCommands(commands)
    initialize = commands.add_parser("init")
    initialize.add_argument("--max-running", type=int, default=4)
    ownership = commands.add_parser("rotate-owner")
    ownership.add_argument("--new-owner", required=True)
    binding = commands.add_parser("bind")
    binding.add_argument("name")
    binding.add_argument("file", type=Path)
    bindings = commands.add_parser("bind-batch")
    bindings.add_argument("manifest", type=Path)
    submit = commands.add_parser("submit")
    submit.add_argument("file", type=Path)
    batch = commands.add_parser("submit-batch")
    batch.add_argument("file", type=Path)
    planned = commands.add_parser("schedule")
    planned.add_argument("file", type=Path)
    resource = commands.add_parser("resource")
    resource.add_argument("name")
    availability = resource.add_mutually_exclusive_group()
    availability.add_argument("--available", action="store_true")
    availability.add_argument("--unavailable", action="store_true")
    resource.add_argument("--capacity", type=int)
    pool = commands.add_parser("pool")
    pool.add_argument("name")
    pool.add_argument("--kind", action="append", required=True)
    fence = commands.add_parser("held-capture-fence")
    fence.add_argument("--policy", type=Path, required=True)
    fence.add_argument("--policy-sha256", required=True)
    fence.add_argument("--allowance-directory", type=Path, required=True)
    fence.add_argument("--job", action="append", required=True)
    claim = commands.add_parser("claim")
    claim.add_argument("--worker", required=True)
    claim.add_argument("--pool")
    claim.add_argument("--claim-file", type=Path, required=True)
    grouped = commands.add_parser("claim-group")
    grouped.add_argument("--worker", required=True)
    grouped.add_argument("--pool", required=True)
    grouped.add_argument("--registry", type=Path, required=True)
    grouped.add_argument("--claim-dir", type=Path, required=True)
    renew = commands.add_parser("heartbeat-group")
    renew.add_argument("--lease", type=Path, required=True)
    grouped_finish = commands.add_parser("finish-group")
    grouped_finish.add_argument("--lease", type=Path, required=True)
    grouped_finish.add_argument("--result", type=Path, required=True)
    heartbeat = commands.add_parser("heartbeat")
    heartbeat.add_argument("--lease", type=Path, required=True)
    finish = commands.add_parser("finish")
    finish.add_argument("--lease", type=Path, required=True)
    finish.add_argument("--result", type=Path, required=True)
    finish.add_argument("--outcome", choices=("completed", "retry", "rejected", "waiting_evidence", "waiting_ci", "waiting_application"), required=True)
    finish.add_argument("--reason", required=True)
    finish.add_argument("--output-root", type=Path)
    status = commands.add_parser("status")
    status.add_argument("--job")
    status.add_argument("--after")
    events = commands.add_parser("events")
    events.add_argument("--after", type=int)
    events.add_argument("--through", type=int)
    artifact = commands.add_parser("artifact")
    artifact.add_argument("sha256")
    args = parser.parse_args()
    try:
        if args.command == "events" and (args.after is not None or args.through is not None):
            sys.stdout.buffer.write((canonical(event_window(args.store, args.owner, args.after, args.through)) + "\n").encode("utf-8"))
            return 0
        with Ledger(args.store, args.command == "init", getattr(args, "max_running", 4)) as ledger:
            if args.command != "rotate-owner":
                check_owner(ledger.db, args.owner)
            if args.command == "rotate-owner":
                if args.owner is not None:
                    raise ValueError("owner rotation must not reuse a supervised invocation")
                response = rotate_owner(ledger, args.new_owner)
            elif args.command == "init":
                response = {"store_version": 4, "max_running": ledger.db.execute("SELECT value FROM settings WHERE key='max_running'").fetchone()[0]}
            elif args.command in {"enqueue", "cancel-request", "queue-status", "queue-config"}:
                response = shared_dispatch(ledger, args)
            elif args.command in {"failure-status", "failure-replay", "failure-handled"}:
                response = DispatchFailure(ledger, args)
            elif args.command == "bind":
                response = ledger.bind(args.name, args.file)
            elif args.command == "bind-batch":
                response = bind_batch(ledger, args.manifest)
            elif args.command == "submit":
                response = ledger.submit(read_record(args.file))
            elif args.command == "submit-batch":
                record = read_record(args.file)
                if set(record) != {"jobs"}:
                    raise ValueError("batch record must contain only jobs")
                response = ledger.submit_many(record["jobs"])
            elif args.command == "schedule":
                response = schedule(ledger, read_record(args.file))
            elif args.command == "resource":
                response = ledger.resource(args.name, True if args.available else False if args.unavailable else None, args.capacity)
            elif args.command == "pool":
                response = ledger.pool(args.name, args.kind)
            elif args.command == "held-capture-fence":
                if args.owner is None:
                    raise ValueError("held capture fence requires the active supervisor owner")
                response = InstallHeldCaptureFence(ledger, args.policy, args.policy_sha256, args.allowance_directory, args.job)
            elif args.command == "claim-group":
                if args.claim_dir.exists() or args.claim_dir.is_symlink():
                    raise ValueError("group claim destination already exists")
                registry = read_record(args.registry)
                if set(registry) != {"group_registry_version", "kinds"} or type(registry["group_registry_version"]) is not int or registry["group_registry_version"] != 1:
                    raise ValueError("group registry must use version 1")
                claims = claim_group(ledger, args.worker, args.pool, registry["kinds"])
                if claims:
                    write_group(args.claim_dir, claims)
                response = {"count": len(claims)}
            elif args.command == "heartbeat-group":
                response = renew_group(ledger, read_group(args.lease))
            elif args.command == "finish-group":
                response = finish_group(ledger, args.lease, args.result)
            elif args.command == "claim":
                response = claim_to_file(ledger, args.worker, args.pool, args.claim_file)
            elif args.command in ("heartbeat", "finish"):
                lease = read_record(args.lease)
                job_id = lease["job"]["id"]
                token = lease["lease_token"]
                if args.command == "heartbeat":
                    response = ledger.heartbeat(job_id, token)
                else:
                    owner_pin = owner_digest(args.owner) if args.owner is not None else None
                    response = ledger.finish(job_id, token, args.outcome, args.result, args.reason, args.output_root,
                                             owner_pin=owner_pin)
            elif args.command == "status":
                response = ledger.status(args.job, args.after)
            elif args.command == "events":
                response = ledger.events()
            else:
                response = {"sha256": args.sha256, "size_bytes": ledger.objects.verify(args.sha256), "path": str(ledger.objects.path(args.sha256))}
        sys.stdout.buffer.write((canonical(response) + "\n").encode("utf-8"))
        return 0
    except StaleLease as error:
        sys.stderr.buffer.write((f"controller stale lease: {error}\n").encode("utf-8"))
        return 3
    except StaleOwner as error:
        sys.stderr.buffer.write((f"controller stale supervisor owner: {error}\n").encode("utf-8"))
        return 5
    except InvalidOutput as error:
        sys.stderr.buffer.write((f"controller invalid output: {error}"[:4096] + "\n").encode("utf-8"))
        return 4
    except ValueError as error:
        sys.stderr.buffer.write((f"controller error: {error}\n").encode("utf-8"))
        return 1
    except sqlite3.Error as error:
        sys.stderr.buffer.write((canonical({"event": "controller_sqlite_error", **error_detail(error)}) + "\n").encode("utf-8"))
        return 1
    except (OSError, TypeError, KeyError, RecursionError) as error:
        sys.stderr.buffer.write((f"controller error: {type(error).__name__}; request not committed\n").encode("utf-8"))
        return 1


if __name__ == "__main__":
    sys.exit(main())
