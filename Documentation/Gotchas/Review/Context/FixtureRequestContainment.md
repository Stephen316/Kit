# Context fixtures must keep requests inside their working directory

The context CLI now rejects an input path outside its current working directory.
The older budget fixture placed `Input.json` beside its temporary repository while running the CLI inside that repository.
All eight budget cases consequently failed at the input boundary after integration with the protected-path validator.

Write the fixture request inside the temporary repository.
Keep the production containment validator unchanged.
This preserves the real Git and subprocess boundaries for every case.
