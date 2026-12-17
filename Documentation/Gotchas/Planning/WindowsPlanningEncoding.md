# Windows planning generation needs UTF-8

The planning builder reads source pages with Python's default text encoding.
On this Windows Python 3.14 environment, that default decoded UTF-8 text as a legacy code page.
Generated arrows and other non-ASCII text became incorrect even though generation completed.

Run the existing builder with `python -X utf8 re/automation/Planning/Build.py`.
Use the same option with `--check`.
Regenerate task-owned output and inspect its diff before publication.
This workaround changes no historical receipt or native artifact.
