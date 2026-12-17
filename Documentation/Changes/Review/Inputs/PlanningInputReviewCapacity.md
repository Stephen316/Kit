# Planning input review capacity

The full-source reviewer accepts `Documentation/Planning/Links.json` up to 200,000 bytes. Other source files retain their 160,000-byte limit. This permits exact review and reconstruction of the growing planning input while keeping the complete source in the existing 900,000-byte context budget. Oversized, missing or omitted inputs still prevent complete coverage; generated views require exact trusted reconstruction.

The shared generated-coverage process exercises a planning input above 160,000 bytes, budget pressure and rejection above the scoped limit. The current PR records the executed process and remote CI results.

A Windows process probe accepted the complete 170,000-byte planning input and rejected a 200,001-byte planning input and a 170,000-byte unrelated input. The first probe exposed a temporary working-directory cleanup error; it passed after the probe left that directory before cleanup. A separate full reconstruction probe exceeded its existing 180-second Windows subprocess timeout, and its temporary SQLite file was briefly locked during cleanup. No full reconstruction pass is claimed from that run.

The first Linux compatibility run reconstructed the expanded input but its budget fixture found a normalized baseline of 875,638 bytes, exceeding its old 870,000-byte padding target. The revised 899,000-byte fixture target requires positive padding, proves the untrimmed request exceeds 900,000 bytes, and retains the complete-input, no-omission and exact-reconstruction assertions. The resulting pressure case passed in the full Linux reviewer process compatibility run for source commit `58719cabb`, run `49318903130`, job `151756443846`.
