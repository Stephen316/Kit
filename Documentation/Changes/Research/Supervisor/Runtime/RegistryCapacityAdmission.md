# Registry capacity admission

Desktop registry runs check whether every case could fit individually before
charging the batch. The check uses the desktop scheduler's author and reopen
estimates and reserve. The configured desktop oracle wait bounds this
capacity wait. Zero permits only an immediate check. A timeout raises an
alert before any case charge. A graceful stop ends the wait. The scheduler
still controls actual grouping and launch admission as memory changes.

Only the registry loop can submit learning work. Future callbacks publish
already scheduled results, including when an infrastructure failure ends
capture while queued work completes.

Offline replay of the ten refused cases required 4 GiB physical and 5 GiB
commit headroom. The recorded physical headroom fell below that threshold.
A low-memory process run held before charging. A callback with a closed
executor left the new receipt pending. All 393 planned cases across 196
recipes produced capacity estimates. Native execution remains unverified.

Frozen cases are revalidated per recipe before scheduling. In a separate
replay, corrupting one saved scale recipe held that recipe alone and left
the other 195 plans eligible for their normal checks. A stop observed before
charging prevents the batch. A charge already in progress retains its usual
accounting and cleanup requirements.
