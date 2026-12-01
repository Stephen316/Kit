# Scoped review queue security

Scoped and full prompt builders have separate entry points selected by the host
runtime. Scoped input retains manifest digest and scope identity checks. Process
fixtures use fixed Python command names; their parent selects the active pinned
interpreter directory through PATH, including Windows.

Candidate `4d05e79b593c93d4eb207806e9506bccf59c974e` reported eight JavaScript
CodeQL findings. These repairs address those command and bypass flows without
suppressions. Typing, steering and syntax pass locally; fresh CodeQL, process
execution and native queue acceptance remain pending.

Candidate `9c795715d388f227bb155478982f8d4f9e9dced2` passed JavaScript
analysis, then Python CodeQL rejected implicit adjacent-string concatenation in
the scoped provider argument. Explicit concatenation preserves the same single
argument; fresh security and native process acceptance remain pending.
