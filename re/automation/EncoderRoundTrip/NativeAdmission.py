from collections import Counter, defaultdict
from dataclasses import dataclass, field


PRODUCERS = {"author", "edit"}
MAX_VERIFIER_BURST = 2


@dataclass(eq=False)
class AdmissionTicket:
    workload: tuple[str, int]
    queued_at: float
    retry_at: float = 0.0
    hold_until: float | None = None
    blocked_at: float | None = None
    blocked_reason: str | None = None
    blocked_seconds: Counter = field(default_factory=Counter)

    @property
    def role(self):
        return self.workload[0]

    def account_block(self, now):
        if self.blocked_at is not None:
            self.blocked_seconds[self.blocked_reason] += now - self.blocked_at
            self.blocked_at = None
            self.blocked_reason = None


class NativeAdmission:
    def __init__(self, sample_seconds):
        self.sample_seconds = sample_seconds
        self.pending = []
        self.verifier_burst = 0
        self.peak_pending = 0
        self.roles = defaultdict(Counter)

    def enqueue(self, workload, now):
        ticket = AdmissionTicket(workload, now)
        self.pending.append(ticket)
        self.peak_pending = max(self.peak_pending, len(self.pending))
        return ticket

    def select(self, now):
        eligible = [ticket for ticket in self.pending if ticket.retry_at <= now]
        producer_waiting = any(ticket.role in PRODUCERS for ticket in self.pending)
        verifier_first = not producer_waiting or self.verifier_burst < MAX_VERIFIER_BURST
        if verifier_first and any(
            ticket.hold_until is not None and now < ticket.hold_until
            for ticket in self.pending if ticket.role == "reopen"
        ):
            eligible = [ticket for ticket in eligible if ticket.role not in PRODUCERS]
        preferred = {"reopen"} if verifier_first else PRODUCERS
        return next(
            (ticket for ticket in eligible if ticket.role in preferred),
            eligible[0] if eligible else None,
        )

    def defer(self, ticket, reason, now, delay):
        ticket.account_block(now)
        ticket.blocked_at = now
        ticket.blocked_reason = reason
        ticket.retry_at = now + min(delay, self.sample_seconds)
        if ticket.role == "reopen" and reason in {"memory", "commit"} and ticket.hold_until is None:
            ticket.hold_until = now + self.sample_seconds

    def reconsider(self):
        for ticket in self.pending:
            if ticket.blocked_reason != "launch_spacing":
                ticket.retry_at = 0.0

    def finish_wait(self, ticket, now, granted):
        ticket.account_block(now)
        self.pending.remove(ticket)
        totals = self.roles[ticket.role]
        totals["granted" if granted else "cancelled"] += 1
        elapsed = now - ticket.queued_at
        totals["queued_seconds"] += elapsed
        totals["selection_wait_seconds"] += max(0.0, elapsed - ticket.blocked_seconds.total())
        for reason, duration in ticket.blocked_seconds.items():
            totals[f"wait_{reason}_seconds"] += duration
        if granted and ticket.role in PRODUCERS:
            self.verifier_burst = 0
        elif granted and ticket.role == "reopen":
            if any(waiting.role in PRODUCERS for waiting in self.pending):
                self.verifier_burst += 1
            else:
                self.verifier_burst = 0

    def note_lifetime(self, role, life):
        totals = self.roles[role]
        totals["observed_lifetimes"] += 1
        totals["startup_seconds"] += life["attached"] - life["started"]
        cleanup = max(0.0, life.get("exit_wait_seconds", 0.0))
        totals["cleanup_seconds"] += cleanup
        totals["attached_work_seconds"] += max(0.0, life["ended"] - life["attached"] - cleanup)

    def snapshot(self):
        return {
            "pending": dict(Counter(ticket.role for ticket in self.pending)),
            "peak_pending": self.peak_pending,
            "verifier_burst": self.verifier_burst,
            "roles": {
                role: {name: round(total, 6) for name, total in counts.items()}
                for role, counts in self.roles.items()
            },
        }
