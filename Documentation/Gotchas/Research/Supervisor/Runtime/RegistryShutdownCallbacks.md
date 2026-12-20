# Shutdown callbacks can obscure the original admission refusal

A memory refusal in batch `6bd40b4131d57ba6` published rejected receipts
before the second infrastructure failure stopped the registry. Older learning
callbacks discovered the new receipts during executor shutdown and tried
to submit work. The resulting runtime errors obscured the initial refusal.

Read the alert, oracle admission and desktop group plan together. Keep the
original charges and receipts. Check capacity before charging, and leave
discovery of newly completed recipes to the owner loop.
