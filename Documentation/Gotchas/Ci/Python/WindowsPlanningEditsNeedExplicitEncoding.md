# Windows text edits need an explicit UTF-8 encoding

A UTF-8 source file can be read successfully with the wrong Windows locale
encoding. Rewriting that decoded text as UTF-8 then changes existing punctuation
without raising an error.

A planning-register edit ran Python 3.14 without `PYTHONUTF8=1` and used
`Path.read_text()` without an encoding. The diff changed existing en dashes
to mojibake in the backlog and automation register. The problem was found
before commit. The coordinator restored those task-owned edits from the exact
base and reapplied the additions with `encoding="utf-8"` on every read.

Use an explicit UTF-8 encoding for both reads and writes of maintained Markdown
and JSON. Set `PYTHONUTF8=1` for the planning generator and other existing
commands that rely on the process default. Review the diff for changes outside
the intended task and regenerate the views after repairing the sources.

The [linked-reader checkpoint](../../../Changes/Planning/ReaderWriterLinkedReaderVerification.md)
records the owning verification work. No corrupted source was committed.
