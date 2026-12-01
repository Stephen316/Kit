# Keep script paths separate from process arguments

Joining a script name and its arguments with path.join produces one nonexistent
filename rather than an executable script followed by separate arguments.
Candidate cb8d988d61aa6125f0d7c937afe256e31f4324e7 exposed this in the scoped
review fixture. Resolve only the first argument against the trusted script
directory, then spread the remaining arguments into the process argument array.
