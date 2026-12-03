# Source-free circular literal V2

The V2 research constructor generates one directly owned, untapered, circular XY TwoSides extrusion from positive plain millimeter literals. It retains the user's literal text and writes the native centimeter value into both reciprocal parameter fields. The live journal and saved physical solid use those exact signed centimeter stations before any native rebuild. Neutral inspection exposes each station as its centimeter value multiplied by ten.

## Reproduce

Use the repository's pinned Python 3.14 environment and set `PYTHONPATH` to the clean SDK checkout's `src`. The output path must be unused.

```text
python -B re/Fusion/SourceFreeSpanEdit/LiteralV2.py REQUEST.json UNUSED.f3d
python -B -m KitCli decode UNUSED.f3d --output UNUSED.json
python -B re/Fusion/SourceFreeSpanEdit/LiteralV2Ladder.py SDK_CHECKOUT UNUSED_OUTPUT
```

```json
{"title":"Literal V2 cylinder","x_mm":20,"y_mm":15,"radius_mm":10,
 "along_expression":"20 mm","against_expression":"12.625 mm"}
```

The supported grammar is an ASCII integer with optional fractional digits, one ASCII space and lowercase `mm`. The integer may be zero only with a nonzero fraction and does not have leading zeroes. V2 rejects signs, exponents, arbitrary whitespace, other units, expressions, and distances that become equal in the evaluated geometry. The numeric sketch center and radius inputs are in millimeters.

## Arithmetic and qualification boundary

The expression-unit research under `re/Fusion/SwarmSpanNativeAudit/ExpressionUnits` at commit `54a5a2ef353161b6b6cd8a51fc8f152cf2dabf62` binds 997 raw/source observations and 560 distinguishable multiply/divide values. The recorded evidence SHA-256 is `dbbbf111b3d41b4bc80d7f6f444c08fc049d966715736c973403309e2c9d02d7`. The plain positive path used here evaluates `float(literal) * 0.1` as binary64. A prior 12.625 mm native observation had a value that was already evaluated on open and a cap still stored at the precomputed divided station. Its rebuilt cap followed the multiplied value. V2 aligns both fields and cap stations during generation. The 12.625 mm literal evaluates to `0x1.4333333333334p+0` cm, and its neutral projection is `0x1.9400000000001p+3` mm. The literal remains `12.625 mm`.

The exact checks cover drivers and all three cap-carrier types in both live journal and saved solid. The independent profile and sketch sheets remain on Z=0. The archive is generated from request and format rules without reading a source CAD file. Prior [direct-owned](DirectOwned.md), [symmetric](Symmetric.md) and [reverse](Reverse.md) scripts and receipts retain their original semantics. Negative literal wire observations alone do not establish exact reverse cap reconstruction. Symmetric total and per-side arithmetic also need separately measured driver-to-cap behavior before any V2 expansion. V2 excludes these modes.

## Offline evidence

The [receipt](LiteralV2Receipt.json) binds the exact producer code, runtime, vocabulary resources, four generated requests and archived outputs. All four passed exact reciprocal wire, live and saved cap-station, strict SDK and neutral JSON checks. The local offline verifier refused four altered archives carrying a one-ULP saved cap change even though the ordinary SDK still reads them. It also refused a legacy divided-value archive and eleven unsupported inputs. A fresh ordinary CLI process returned the discriminating cap's exact neutral bit pattern and refused public conversion before creating the destination.

The native intake must record the exact original generated candidate before rebuild, including both native drivers and physical cap bit patterns. Compare the same facts after rebuild and through independent along and against edits, restorations, saves and fresh process reopens. Effective physical material, appearance, solid flags and healthy exact-build controls still require native measurements. These offline results preserve public guards and do not qualify the generated archives for native acceptance.
