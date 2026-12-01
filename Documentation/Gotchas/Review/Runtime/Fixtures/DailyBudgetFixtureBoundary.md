# Daily budget fixtures must track the admission boundary

Raising the configured daily cap from forty to one hundred dollars left old
last-slot and shared-full ledger fixtures below the real limit. Candidate
5f404aa896ffcbc74eb74faf4dc59b4aad946c0d exposed the mismatch. Update the
ledger amounts together with the asserted cap; retain rejection of the next
reservation and idempotent actual-usage settlement. Do not remove the boundary
assertions merely because admission now succeeds at the old threshold.

Publication fixtures must also assert the active daily amount in the deduplicated
bot notice. Candidate 76e1f07e4b3caa0e868efa64bc4c190260b35c90 retained a
forty-dollar notice assertion after admission had moved to one hundred dollars.
