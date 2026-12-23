# Gap Windows paths and status publication

Retained evidence previously nested two full 64-hex directory names. Under a
long research root, ordinary document paths can exceed the legacy Windows
260-character limit. New job directories use a collision-checked prefix and
retain the full identity in a record; old directories remain discoverable. A
short configured root is still necessary when host long paths are unavailable.

On Windows, replacing a status file can fail temporarily while another process
has it open without delete sharing. Gap status publication retries only sharing
and lock violations for a bounded period. A persistent lock reports an error,
and unrelated permission errors are not retried or suppressed. See
[the gap supervision change](../../../../Changes/Research/Working/GapSupervisorEvidenceAndWindows.md).
