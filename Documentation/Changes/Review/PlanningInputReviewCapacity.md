# Planning input review capacity

The full-source reviewer accepts `Documentation/Planning/Links.json` up to 200,000 bytes. Other source files retain their 160,000-byte limit. This permits exact review and reconstruction of the growing planning input while keeping the complete source in the existing 900,000-byte context budget. Oversized, missing or omitted inputs still prevent complete coverage; generated views require exact trusted reconstruction.

The shared generated-coverage process exercises a planning input above 160,000 bytes, budget pressure and rejection above the scoped limit. The current PR records the executed process and remote CI results.
