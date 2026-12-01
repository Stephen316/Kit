# Send large prompts through standard input

Candidate fa663c9e444d3d164a764a85bf9507295329f5d9 reached runtime execution
but Linux rejected its large prompt as a single process argument with E2BIG.
Pass prompt bytes through standard input and keep small runtime settings in the
argument array. The complete prompt and runtime assertions remain unchanged.
