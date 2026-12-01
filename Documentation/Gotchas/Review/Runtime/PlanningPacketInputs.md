# Full planning inputs need their own packet allowance

An ordinary Links.json can exceed 80,000 bytes per version. Requiring both versions to fit in the 36,000-byte diff allowance makes exact generated reconstruction unusable for normal planning changes. [Review evidence](https://github.com/TryUniCAD/Kit/pull/432#discussion_r4747983914).

Reserve a separate bounded space for full immutable before/after inputs, verify source identity and bytes, and disclose any missing inputs. Keep exact generator reconstruction and semantic assessment required. The real Git/process case supplies both versions of an 81,000-byte input through this path; native execution remains pending.
