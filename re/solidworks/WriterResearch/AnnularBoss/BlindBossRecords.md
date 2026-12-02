# Bounded terminal annular Boss records

`BlindBossRecords.py` generates four physically bounded records for the
ordinary version-19000 terminal forward blind Boss. Its input names the
actual local profile, ordered inner then outer contour members, one
configured solid output atom, feature name and identity, and a positive
driving depth and local parameter name. It requires the caller's current
archive allocation map. It emits individual fragments for later
composition. It does not construct an extrusion record or a complete file.

The [single-circle Boss constructor and measured edit evidence](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/CircleExtrusionSynthesis2026.md)
already establish the common feature, end-specification and driven length
rules. The common node-name, length-parameter and archive-allocation
primitives are reused here, alongside the current rectangle forward end's
field order. The [annular chains](ContourChains.md) and
[empty cache route](EmptyContourCaches.md) are separate profile records.

| D19 resolved span | Complete bounded record | Input or constructor rule |
| --- | --- | --- |
| `[10876,10953)` | Extrusion class, feature name, inherited node prefix and `f60` parent | Generated tree ID and name, ordinary node flags, a single compact link to actual profile object 183 |
| `[11074,11108)` | Configured output roster before the first body chooser | `f528` points to actual configured atom 58. The matching `f498` ID 101 belongs to atom producer 34. Companion routing selectors are the witnessed single-output grammar |
| `[12001,12042)` | `moEndSpec_c` prefix through its two blind codes | One direction, forward, no separate direction reference, no flip, no standalone start override in this prefix |
| `[12795,12838)` | `moLengthParameter_c` and name node within the actual distance display | D1 and 11.731 mm from the neutral request, stored as binary64 metres at `[12829,12837)` |

The pinned linked #121 decoder completes both Config and Resolved.
It independently finds terminal extrusion object 220, its actual
profile parent and its one solid output. It follows `f818.f18` from
end object 255 to display object 257, then the feature dimension
handle 259 and parallel distance dimension 261 to length parameter
262. The source-owned profile and configured body identity establish
the scoped output relationship. The raw name-node flags and roster mode
words alone establish no broader body operation semantics.

## Physical and adversarial checks

The four D19 ranges match native bytes with these SHA-256 values in
the table order.

- `71f4ec5cae8cab12824088414755e13cbda712573dc43f3bfe1f1dc84930a1db`
- `6a639f924bef6351b982cd5d810539926da3d88f92c8be3802eace13952f218f`
- `aa481ef1d96dd5f77df81f443cdd185d769e2fb9be59c9239d02c304b751a079`
- `36d1961e1d070fbe70bda8bfa88e73c7e999f6e3fe38bd0ddae69309ab890f46`

The independently authored ControlCircle reproduces all four records,
including its 7.713 mm depth. D20TwoCircles reproduces the parent, end
and depth records but has two configured output atoms, for IDs 101 and
102. Its source roster is read and linked exactly, and the scoped
single-output writer rejects that map. The two control results provide
ordinary wire-layout evidence independent of the annular construction.

A separate 19.375 mm depth edit alters only the owning eight-byte
scalar range. Translating and resizing the authored sketch, with
independently reassigned feature, body and archive identities, leaves
the same depth representation and emits a separately checked output
roster. A forged wire profile pointer to another allocated profile
and a forged output ID are rejected. The writer also rejects a foreign
profile or contour node, crossed ring order, a foreign configured
atom, reverse direction, and a negative depth.

```powershell
python re/solidworks/WriterResearch/AnnularBoss/VerifyBlindBossRecords.py --source $d19Archive --circle $controlCircle --disjoint $d20Archive --reader $pinnedPr121Checkout
```

The [discovery manifest](DiscoveryCorpus.json) pins all three sources.
Use a trusted exact #121 checkout. Two fresh verifier processes returned
the same JSON record and LF with SHA-256
`322fd1cfa1783371f369e3cea60799201f4bee2e68136667fd66d54d4e206465`.
The preceding empty-contour/cache proof reproduced its previous digest.

## Remaining owner measurements

The [primary and companion chooser](PrimaryChooser.md) verifies the
explicit D19 `f4a8/f4b0/f4c0` branch. D20 omits the third chooser.
The [distance display](DistanceDisplay.md) covers the active driver,
the following sketch-plane start and the outer extrusion return. The
[terminal sequence](TerminalSequence.md) joins them with the roster,
chooser and partition bridge on one archive map. The [inherited Boss
base](BossBase.md) extends that composition to the actual Boss
definition. Configuration links and the five end properties remain
outside the composed emitter. The public writer
still requires complete admitted semantics and revision-bound
measurements.

Use the already requested whole-sketch vs shaded annulus selection
contrast to capture the reached chooser routes and same-file references
without changing depth, direction or profile. Retain the separately
requested depth-only fresh save and reopen to distinguish current
distance-value and presentation copies from stable configuration
and body selection state. A new accepted native output and held-out
generation remain pending.
