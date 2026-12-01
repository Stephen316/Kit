# Adjacent configuration strings look like missing list separators

Python combines adjacent literals inside a command-argument list, but CodeQL
reports py/implicit-string-concatenation-in-list. Use explicit concatenation when
one argument intentionally spans lines. Keep the provider table as one argument;
adding commas between its fragments would change client behavior.

Queue candidate `9c795715d388f227bb155478982f8d4f9e9dced2`, run 46665454059,
records this finding. The repair preserves the exact argument bytes.
