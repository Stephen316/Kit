# Annular profile framing and cold resolved stream

`ProfileFraming.py` constructs one ordinary resolved circular profile
from typed owner inputs. The opening allocates the real profile name
and sketch using the earlier Origin sketch class. It reuses the
inherited feature's release, update and FILETIME rules. The post-U1
manager emits the ordinary solved planar route with empty deferred
dimensions, offsets, relation tools, equation map and coincidence
maps. It derives the point creation counter from points plus one,
and the arc marker and modification counters from permanent arcs
plus one. D19's shared centre makes the point counter differ from
the two-disjoint-circle source at the same arc count. The
[independent circle-set construction](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/CircleSetSynthesis2026.md)
and typed `ResolvedSketch.py`/`ResolvedProfile.py` establish the
underlying owners. No saved coordinate or packed field row supplies
output.

The principal support serializer binds the actual part and datum,
creates a new `moCompRefPlane_c` and unit-component alias, writes that
datum's declared reference clock, and derives its orientation from
the principal datum frame. It keeps profile access distinct from
the reference and feature clocks. Top and Right controls independently
exercise the 72-byte explicit basis, including Right signed zeros.
The complete annular stream currently requires Front support.

| D19 resolved range | Result |
| --- | --- |
| `[5838,6049)` | Exact 211-byte profile opening, SHA-256 `c76953898ffa7b1be1644b06a1d49a1430e85fb8e6b83c277733a98cfa976f90` |
| `[10319,10491)` | Exact 172-byte U1 return and sketch managers, SHA-256 `154ecbb2838366b69a995f996d6de876fe3c4fb2d2554a17319d38a568e7444d` |
| `[10709,10876)` | Exact 167-byte support and profile return, SHA-256 `06e9ff60ab873addbd79b401b43ff49a823c2f5ba1236f9703e550ac762e551b` |
| `[5838,10876)` | Full generated profile, 5,038 bytes, SHA-256 `0f535c96de8706eddc18b9ac2fd40d1fee49838aa8bb18b006079b87e613ccc6`. Only the original eight [U1 bytes](RadialPresentation.md#physical-evidence) differ. The writer reaches archive slot 219 at the Boss definition. |

The seven frozen source controls reproduce all three bounded framing
intervals exactly. The full D19 composer reuses the actual point and
G1 drivers, both U1 parents, empty region managers, nested chains,
empty trim caches and actual principal support. The verifier rejects
a foreign datum with an identical persistent ID before serialization.
It uses the original source and resolved digests recorded in the
earlier radial and terminal verifiers and reads no held-out files.

```powershell
python -B re/solidworks/WriterResearch/AnnularBoss/VerifyProfileFraming.py --source $d19Archive --circle $controlCircle --disjoint $d20Archive --radius $d01Archive --eight $d21Archive --reader $pinnedPr121Checkout
```

Two fresh runs produced identical JSON plus LF with SHA-256
`62b46b560e306dfbb1b17f18839f7a5e83c1278227543526b52a80e9f649db91`.

## Executable cold construction

`AnnularResolved.build_cold_annular_resolved` accepts the generated
configuration's `PartArchiveState`, a modeled `ResolvedSystem`, the
actual `ConfigAtomBinding`, and `AnnularProfileInput` and
`AnnularTerminalInput`. It returns bytes and the complete allocator
state plus profile, sketch and Boss object slots. It runs the
ordinary default-feature generation, the complete annular profile and
terminal Boss writer on one map. This cold-new route explicitly files
the ordinary fresh solid's constructor-zero end properties. It
cannot accept saved end words or replace the separate per-field
original-source refusal in `TerminalSequence.py`. The `f128` merge
request remains an independent explicit input. `cmgr_f658=1` is the
reader context for the generated empty MBSM trailer.

```powershell
python -B re/solidworks/WriterResearch/AnnularBoss/VerifyColdAnnularResolved.py --reader $pinnedPr121Checkout
```

The executable generates two independent models and invokes fresh
pinned #121 typed reads to complete EOF. Neither worker needs a native
archive or extracted saved fields. The verification builds a separate
synthetic Config seed using the ordinary Config fixture and a typed
in-memory header self owner. The Config seed is used only to establish
the real object map and verify linked reads. Its current mass cache is
rectangle-specific and therefore cannot be used for annular delivery.

Both cold generated streams have 19 roots and 13,786 bytes. The SDK
readback reaches profile/sketch/Boss slots 174/176/211, persistent
profile/Boss IDs 52/71, both owned lengths and the editable named
Boss depth. Radius and depth changes preserve those allocations.
The stream SHA-256 values are
`372c26eac22294da72dc179d3a9bdcc1f86e9e0166eed90da5647b0d511aa755`
and `69973677b228952f0aef7a961a1ff1629e2af865c34ecf9e9ca9cd80f606213b`.
The two entire fresh reports match at JSON plus LF SHA-256
`b8931738c8c669974e3be80d4ab4e4e8998c5883612d60c03b4f8eba7c56ac5b`.

Full cold archive delivery still needs an annular Config mass/cache
policy, actual generated partition and mark lifecycle, complete
matched packaging, and native load/rebuild/independent edit/save
evidence. Source-exact conversion additionally needs the D19
`DelInitFace` and `KnitRes` semantics and its unresolved U1 arithmetic.
No native CAD process, REA session or held-out files were used.
