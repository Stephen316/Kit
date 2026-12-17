# Passing variant evidence needs the exact source pin

## Expectation

Three accepted cases can appear sufficient to qualify a variant for a newly fixed source.

## Actual behavior

Aggregating observations without filtering their source permits historical acceptance to qualify an untested pin.
A serial-only host can also strand probation if a scheduled canary holds passing work while requiring three workers.

## Workaround

Filter normal acceptance by the exact source pin.
Re-enable exclusions only through a native canary whose source contains its declared fixes.
Defer that canary during serial probation or memory refusal while ordinary passing captures continue.
Publish both the parked variant and the deferred-canary reason in retained status evidence.
