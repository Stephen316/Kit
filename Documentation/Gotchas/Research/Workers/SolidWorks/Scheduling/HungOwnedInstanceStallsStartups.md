# A hung owned SOLIDWORKS stalls every new SOLIDWORKS start

## Expectation

A start that never registers its owned automation object looks like a fault in that start, an add-in or the attach code. Retrying the start, staggering it or disabling an add-in should clear it.

## Observed behavior

The fault is in a different, already attached SOLIDWORKS instance. Its UI thread stops pumping messages: in the observed cases it spun at one full core during authoring. While it is hung, every new SLDWORKS process stays on the splash window at about 50 MB working set, 0.15–0.4 s CPU and 7 threads. It never registers in the running object table. One send-to-all-windows step in early startup appears to wait on the hung window; each attached instance owns an `OleDdeWndClass` DDE server window.

Canary evidence from 2026-12-11 for bundle `d2278c989`:

- Canary 1: owned pid 8176 (revolve-midplane author) attached at 09:45:49 and hung. All 11 later starts, from 09:46:15 to 09:58:30, stalled at the splash window. The first start after pid 8176 was killed at 10:20:17 attached in 7 s. That canary was archived as a CAM add-in hang. Disabling the CAM startup add-ins did not change the next canary.
- Canary 2: owned pid 34440 (P02, `diameter_mm` 10.0, author) attached at 10:26:41 and hung for 764 s. All 10 starts from 10:27:35 to 10:37:55 stalled. The first start after pid 34440 exited attached in 9 s. Its lifetime receipt records an RPC disconnect with `timed_out: false` (see `first-yqqb99i_/Lifetime.json`). `IsHungAppWindow` was true on every window of the UI thread, and that thread alone used the CPU.

The P02 retry completed. Under `D:/Cg27A/BoundaryCanary-d2278c989/Casee2d5280d9cf7e3cc/`, `first-timings.json` records 738.718255 s for baseline authoring (pid 20376). `second-timings.json` records 813.0336176 s for baseline reopen (pid 44328). Both receipts have `completed: true` and no failed stage. The corresponding `first-s5c41_kb/Native.json` and `second-hk9yftb3/Native.json` identify the same saved baseline. `DesktopGroup2.Recovery.json` records two author attempts, one reopen attempt and `second-completed`.

These stage timers measure elapsed work. A positive `IsHungAppWindow` sample identifies a window that stopped processing messages. The receipts do not time continuous window unresponsiveness across either successful stage. A phase deadline expiry is recorded separately as `timed_out: true`. The 1200 s default allows these operations to finish while retaining a bounded stall stop.

The `owned_rot` value in an attach failure is a poll counter, not a count of ROT entries. A value near 575 only means that the attach loop polled for 120 s.

## Workaround

Detect hangs by window state on the owned, attached process, not by attach timeouts. The [owned hang watchdog](../../../../../Changes/Research/Supervisor/Catalogue/OwnedHangWatchdog.md) stops only the hung owned process and holds new launches while any owned instance is hung. A start that fails while a sibling was hung does not use one of its group's attempts.
