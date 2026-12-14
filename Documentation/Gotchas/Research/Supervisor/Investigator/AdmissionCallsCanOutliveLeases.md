# Admission calls can outlive leases

Expected: a live native worker with a four-hour execution timeout keeps its shorter ownership lease while another decoder is admitted.

Observed: the pinned older supervisor spent over 64 seconds in admission while the native lease lasted 60 seconds. Its next renewal was stale, the native process stopped and the application resource was withdrawn. Raising worker ceilings or upgrading only the outer controller did not change that inner supervisor.

Workaround: use the admitted supervisor implementation that services current ownership, preparation leases, deadlines and cancellation during individual blocking calls. Retain the original native worker registry, actual generated reader configuration, plan, attempts and checkpoints. Recover only the verified withdrawn lease through a predecessor-bound executable overlay after the old owner drains. Do not edit the historical plan or pretend that a newer outer controller changed the pinned inner executor.

The process scenarios exercise claims, input staging and held renewals longer than the native lease, nested slow peer renewal, pause and shutdown, and authenticated checkpoint recovery. Local native receipts retain the original expired outcome. See [the change entry](../../../../Changes/Research/Investigator/SupervisorLeaseServicing.md).
