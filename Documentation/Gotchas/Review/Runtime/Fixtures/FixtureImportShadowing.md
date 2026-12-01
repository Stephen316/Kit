# Sample source files can shadow runtime imports

The scoped process fixture creates Security.py as review data. Python -c adds
its working directory to sys.path, so a runtime import loaded that sample instead
of the trusted Security package in PYTHONPATH. Candidate
71368acf2620c881a4930e9d195a4bfe88184e3d records the failure. Use Python -P for
these subprocesses and retain the explicit trusted script path in PYTHONPATH.
