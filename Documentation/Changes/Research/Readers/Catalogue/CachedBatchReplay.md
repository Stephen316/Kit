# Cache and batch saved-file repairs

The SOLIDWORKS repair programme runs at most two independent proposal and replay workers. Request reservation remains serialized under the programme lock and the existing cumulative call budget. An interrupted reserved request remains recorded. A known provider failure prevents subsequent reservations.

The baseline cache is shared by grouping and candidate checks. Each entry binds the decoder identity, saved file digest and independent native observations. A checked payload digest and source evidence bind each hit. Concurrent reads of the same input share a cache lock.

One disposable Linux container replays a proposal. A trusted controller receives one saved file at a time and starts a fresh reader subprocess for each file. The controller protects its process from inspection by the reader. The container has no network, a read-only filesystem, two process slots and resource limits. A changed control or refuted affected file ends replay early. Receipts record the planned archive count and whether coverage completed. Successful qualification requires the existing independent observations and control.

Use the existing normal programme or saved-file repair command. Existing profiles and their budgets apply. See the [procedure](../../../../Tasks/ResearchCommandLine.md#request-codex-repairs-for-saved-solidworks-cases).

A real saved-file cache inspection reused one cold decode across two concurrent requests. Its warm hit matched an independent decode in 0.024 seconds. The framing inspection replayed a real part twice around a rejected invalid file and matched the single-file reader outputs. These checks used Python processes on Windows. The existing hosted qualification job exercises the Linux container and distinct saved fixtures. Whole-loop throughput remains unmeasured while the local Docker engine is unavailable.

The installed CLI processed two sealed fixture files and resumed with both baseline cache entries retaining their timestamps. The resume took 10.264 seconds including CLI and evidence checks, recorded two repair workers and reserved zero calls while Docker was unavailable.
