# Repair checkout timeout

A full checkout on a busy volume can exceed the normal Git command deadline.
An unconditional directory removal then hides the original error with Windows
error 145. Keep the original error and leave incomplete nonempty directories
for inspection. Use a sparse checkout for census work. Never count checkout
failure as evidence about a CAD feature.
