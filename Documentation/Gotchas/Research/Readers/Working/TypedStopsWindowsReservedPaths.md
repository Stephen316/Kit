# Typed-stop reservation paths on Windows

The typed-stop collector compares slash-normalized source paths against the
reservation manifest. Before this change, manifest paths used native Windows
backslashes, so a reserved path without a matching name pattern could fail the
path exclusion. The hash exclusion is later, after the source is opened.

The collector now normalizes manifest paths to the same slash form before
comparison. This is a source-inspection finding; real Windows behavior has not
been tested. Exclusions and source custody still require native verification.
