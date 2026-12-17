# Continuous window observation

The catalogue watchdog tracks each hung window handle separately. When a handle disappears from a sample its observation ends. A newly hung handle on the same owned process starts a fresh timer. The launch hold still applies while any owned window is hung.

An unattached registration failure qualifies for a blocked retry when a sibling window has at least 30 observed seconds inside that registration interval. Lifetime receipts identify the handle and the overlap in seconds. Six blocked retries are available before further failures consume the ordinary three-attempt budget.

The Windows process probe exercises a window handoff, a short registration overlap, and persistent blocker classification through exhaustion. It uses synthetic processes.
