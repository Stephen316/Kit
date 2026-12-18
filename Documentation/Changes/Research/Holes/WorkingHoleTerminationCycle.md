# Guarded working hole termination cycle

`WorkingHoleTermination.Attach(learning, challenge, run, save, hash_file)` attaches a frozen termination qualification challenge to a working run. It is disabled without an explicit automatic qualification owner, nonzero fixed allowance and the pinned configuration's explicit capture authorization. It invokes `RunHoleTerminationCycle.py` in the pinned capture checkout, with at most three one-step invocations for the two roles and final proof. The cycle uses the existing progress guard and native report validation, charges its dedicated owner ledger before each batch, and holds interrupted attempts instead of repeating them. It replays the independent consumer before presenting a qualified candidate. No production publication or native acceptance is claimed.

Restart discovery must run before selecting a fresh challenge. Orphan termination claims without their allowance are held. The generic `ProgressCapture.ValidateRequest` scope is unchanged; the dedicated termination owner validates the exact frozen requests and uses the existing guard and batch path.

Offline verification exercised the disabled working attachment and isolated subprocess at zero budget. No active guard, native capture, or qualified positive evidence was available for this change.
