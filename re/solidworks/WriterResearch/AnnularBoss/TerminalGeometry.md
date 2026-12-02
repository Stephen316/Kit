# Ordinary annular Boss terminal geometry

`build_annular_terminal_geometry(reader, generation, intent, support, atom)` generates a local
analytic Parasolid transmit for a forward blind extrusion of two concentric Front-plane sketch
contours. The geometry builder sweeps the equivalent radial section about the common axis.
The caller supplies the existing annular Boss intent,
its precise support object and its actual configured solid atom. The returned object retains
both owner identities. The allocator consumes only centre, both radii and blind depth. It reuses
the independent full-sweep neutral geometry builder and the proven periodic cell allocator in
#121 at `9e622542ab662366a47eb45f7b4761c2e5682694`. No save or captured values enter generation.

The local output is 1,970 bytes and contains 37 resident cells. These comprise one body, two
regions and two shells, four faces, eight loop/fin pairs, four circular edges and their carriers,
and two plane and two cylinder carriers. The far cap faces out in +Z, the near cap in -Z and
the inner wall faces into the bore. Each cap meets both walls at distinct rims with opposite
coedge senses. The neutral model defines periodic seams. The corresponding kernel cells
transmit the full-period edges without a separate vertex or point node.

| Independent request | Change from authored request | Local SHA-256 |
|---|---|---|
| Authored | Centre (-13.625, 6.125) mm, outer/inner radii 19.5/8.25 mm, depth 17.375 mm | `e4bfbfdcb380f32ce9976208925807346e20c3450e1652565d13d86de0916f43` |
| Centre | Centre (2.875, -10.5) mm | `db0864cdb8f2f6f3473809c99940efb3755a3d8981c06d405234e102a26ea0c6` |
| Radius | Inner radius 9.375 mm | `17655516260ae888d2631b654aa947e8e946c1d2f939eb5464aa007a136a53a1` |
| Depth | Blind depth 18.625 mm | `77e895ca8f62c9a6c626eb6febdf3a245685239fa1196ca4413e7f4a687873c7` |
| D19 geometry reconstruction | Disclosed concentric discovery intent | `971312330592184b5e2d73cb56c6c39a7c840ca159fff92631da87960694ee26` |

Run the deterministic verification in the task Python environment.

```powershell
python -B re/solidworks/WriterResearch/AnnularBoss/VerifyAnnularTerminalGeometry.py --reader <pinned-121-checkout> --d19 <D19Annulus.SLDPRT>
```

The verifier starts isolated pinned Python processes for generated and source observations.
It checks exact local node round trips and repeat bytes, compares each individual edit with its
expected analytic geometry and refuses eight incorrect inputs, including same-geometry foreign
Boss, atom, part, datum or contour ownership and unsupported direction. The disclosed D19
control, with part hash `2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439`,
agrees in topological incidence and signed wall/cap orientation; centres, radii and depth agree
within one adjacent binary64 step.

## What remains for attached warm generation

The generated scope ends at the local analytic cells. The actual D19 `Contents/Config-0-Partition`
has a different active root/body allocation, 10 body-owned and 12 face-owned attributes,
13 definitions, the world list and index map, and a distinct rollback delta. The typed reader
binds selected mark 7 to `moExtrusion_c.f3d0` object 253 and preceding activation mark 3
to Config `fe38` object 104. The active hash is
`1b04be9c2b3c1b8bb4ed50a8b7752e6e889c0145218d2ab977102d14d7449783` and the delta hash is
`35868a2d97dfc45a1a1d59e88373e9967a683b88dc374478fda4c6c8a0763bd2`. The disclosed
attached single-cylinder writer does not establish radial face-name, face-track and undo
allocation for a second wall. The imported body writer's periodic branch cannot attach these
cells as the Boss's owned body.

Use the existing unsealed concentric discovery capture and its independently saved, rebuilt
control. Compare only the discovery inner radius 3.25→4.875 mm and depth 16.5→21.625 mm
variants against that rebuilt control. Freeze each archive and the decompressed active and
delta hashes. Preserve the actual radii driver and Boss/atom identities, original segment
order, both mark IDs, and typed body, face, attribute definition and tracking rows. The
inner-radius contrast must identify the bore and its two cap rims through body/face ownership.
The depth contrast must identify the far cap and both rim rewrites and the relationship
between the active and undone tracking state. This distinguishes geometric change, save noise,
allocation and persistent names without borrowing warm attachment from a different body.
Native acceptance and reserved held-out evaluation remain pending.
